import os

from pathlib import Path
from urllib.parse import quote

from starlette.applications import Starlette
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send

from postgres_database import postgres_enabled

from production_config import (
    ConfigurationError,
    get_environment,
    validate_runtime_configuration,
)


# Cloud application configuration

FRONTEND_DIRECTORY = (
    Path(__file__).resolve().parent
    / "frontend"
    / "dist"
)

MAX_REQUEST_BODY_BYTES = 1024 * 1024


# Frontend content security policy

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)


# Validate cloud runtime configuration

def configure_cloud_environment() -> bool:

    environment = get_environment()

    on_render = (
        os.getenv("RENDER", "")
        .strip()
        .lower()
        == "true"
    )

    if on_render and environment != "production":

        raise ConfigurationError(
            "Render requires production mode."
        )

    if environment == "production":

        if on_render and not os.getenv(
            "TRADING_JOURNAL_ORIGIN"
        ):

            external_url = os.getenv(
                "RENDER_EXTERNAL_URL",
                "",
            )

            if external_url:

                os.environ[
                    "TRADING_JOURNAL_ORIGIN"
                ] = external_url

        if not postgres_enabled():

            raise ConfigurationError(
                "Cloud production requires PostgreSQL."
            )

    elif os.getenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0",
    ) != "1":

        raise ConfigurationError(
            "Local cloud development must be explicitly enabled."
        )

    return validate_runtime_configuration()


# Combined frontend and API gateway

class CloudGateway:

    def __init__(
        self,
        api_app: ASGIApp,
        frontend_directory: Path,
        production: bool,
    ):

        self.api_app = api_app

        self.production = production

        self.frontend_app = Starlette(
            routes=[
                Mount(
                    "/",
                    app=StaticFiles(
                        directory=frontend_directory,
                        html=True,
                    ),
                ),
            ],
        )

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ):

        # Forward startup and shutdown events.

        if scope["type"] == "lifespan":

            await self.api_app(
                scope,
                receive,
                send,
            )

            return

        # WebSocket connections are not supported.

        if scope["type"] == "websocket":

            await send({
                "type": "websocket.close",
                "code": 1008,
            })

            return

        if scope["type"] != "http":

            return

        path = scope["path"]

        is_api_request = (
            path == "/api"
            or path.startswith("/api/")
        )

        # Apply security headers to HTTP responses.

        async def secure_send(message):

            if message["type"] == "http.response.start":

                headers = MutableHeaders(
                    scope=message
                )

                headers["Cache-Control"] = (
                    "no-store"
                )

                headers["X-Content-Type-Options"] = (
                    "nosniff"
                )

                headers["X-Frame-Options"] = (
                    "DENY"
                )

                headers["Referrer-Policy"] = (
                    "no-referrer"
                )

                headers["Permissions-Policy"] = (
                    "camera=(), "
                    "microphone=(), "
                    "geolocation=()"
                )

                if not is_api_request:

                    headers[
                        "Content-Security-Policy"
                    ] = CONTENT_SECURITY_POLICY

                if self.production:

                    headers[
                        "Strict-Transport-Security"
                    ] = "max-age=31536000"

            await send(message)

        # Reject oversized request bodies.

        async def reject_large_body():

            response = JSONResponse(
                status_code=413,
                content={
                    "detail": "Request body is too large."
                },
            )

            await response(
                scope,
                receive,
                secure_send,
            )

        # Check the declared request size.

        headers = Headers(scope=scope)

        content_length = headers.get(
            "content-length"
        )

        if content_length is not None:

            try:

                declared_size = int(content_length)

                if declared_size < 0:

                    raise ValueError

            except ValueError:

                response = JSONResponse(
                    status_code=400,
                    content={
                        "detail": "Invalid content length."
                    },
                )

                await response(
                    scope,
                    receive,
                    secure_send,
                )

                return

            if declared_size > MAX_REQUEST_BODY_BYTES:

                await reject_large_body()

                return

        # Enforce the limit even for streamed requests.

        body = bytearray()

        while True:

            message = await receive()

            if message["type"] == "http.disconnect":

                return

            chunk = message.get("body", b"")

            if (
                len(body) + len(chunk)
                > MAX_REQUEST_BODY_BYTES
            ):

                await reject_large_body()

                return

            body.extend(chunk)

            if not message.get("more_body", False):

                break

        # Replay the validated body to the application.

        validated_body = bytes(body)

        del body

        delivered = False

        async def replay_body():

            nonlocal delivered

            if delivered:

                return await receive()

            delivered = True

            return {
                "type": "http.request",
                "body": validated_body,
                "more_body": False,
            }

        # Route API requests to FastAPI.

        if is_api_request:

            api_scope = dict(scope)

            api_path = path[4:] or "/"

            api_scope["path"] = api_path

            raw_path = scope.get("raw_path")

            if raw_path and raw_path.startswith(
                b"/api/"
            ):

                api_scope["raw_path"] = raw_path[4:]

            else:

                api_scope["raw_path"] = quote(
                    api_path,
                    safe="/",
                ).encode("ascii")

            await self.api_app(
                api_scope,
                replay_body,
                secure_send,
            )

            return

        # Serve the React frontend.

        await self.frontend_app(
            scope,
            replay_body,
            secure_send,
        )


# Cloud application factory

def create_cloud_app(
    frontend_directory: Path | None = None,
) -> CloudGateway:

    production = configure_cloud_environment()

    directory = Path(
        frontend_directory
        or FRONTEND_DIRECTORY
    )

    if not (directory / "index.html").is_file():

        raise ConfigurationError(
            "Frontend build not found. Build the frontend first."
        )

    from api import create_app

    api_app = create_app()

    # Avoid redirects that lose the /api prefix.

    api_app.router.redirect_slashes = False

    return CloudGateway(
        api_app=api_app,
        frontend_directory=directory,
        production=production,
    )