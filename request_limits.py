from starlette.datastructures import Headers

from starlette.responses import JSONResponse

from starlette.types import ASGIApp, Receive, Scope, Send


# Authentication request size configuration

MAX_AUTH_REQUEST_BYTES = 16 * 1024

AUTH_BODY_ENDPOINTS = {
    "/auth/login",
    "/auth/register",
}


# Authentication request protection middleware

class AuthenticationRequestLimitMiddleware:

    def __init__(self, app: ASGIApp):

        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ):

        # Leave unrelated requests unchanged.

        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"].rstrip("/")
            not in AUTH_BODY_ENDPOINTS
        ):

            await self.app(scope, receive, send)

            return

        headers = Headers(scope=scope)

        content_type = headers.get(
            "content-type",
            ""
        )

        media_type = (
            content_type
            .split(";", 1)[0]
            .strip()
            .lower()
        )

        # Authentication accepts JSON request bodies.

        if media_type != "application/json":

            response = JSONResponse(
                status_code=415,
                content={
                    "detail": "Unsupported request content type.",
                },
            )

            await response(scope, receive, send)

            return

        # Read the request body incrementally.

        body = bytearray()

        while True:

            message = await receive()

            if message["type"] == "http.disconnect":

                return

            chunk = message.get("body", b"")

            # Reject oversized payloads before JSON parsing.

            if len(body) + len(chunk) > MAX_AUTH_REQUEST_BYTES:

                response = JSONResponse(
                    status_code=413,
                    content={
                        "detail": "Request body is too large.",
                    },
                )

                await response(scope, receive, send)

                return

            body.extend(chunk)

            if not message.get("more_body", False):

                break

        # Replay the validated request body to FastAPI.

        delivered = False

        async def replay_body():

            nonlocal delivered

            if delivered:

                return await receive()

            delivered = True

            return {
                "type": "http.request",
                "body": bytes(body),
                "more_body": False,
            }

        await self.app(
            scope,
            replay_body,
            send,
        )