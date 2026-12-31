import asyncio

import pytest
import database
import rate_limiter

from fastapi.testclient import TestClient
from starlette.responses import JSONResponse
from starlette.websockets import WebSocketDisconnect

from cloud_app import (
    CloudGateway,
    MAX_REQUEST_BODY_BYTES,
    configure_cloud_environment,
    create_cloud_app,
)

from production_config import ConfigurationError
from request_limits import MAX_AUTH_REQUEST_BYTES


TEST_PASSWORD = "TemporaryCloudPassword123!"

LOCAL_ORIGIN = "http://127.0.0.1:8000"

TEST_DATABASE_URL = (
    "postgresql://test:test@localhost/journal_test"
)

SAMPLE_TRADE = {
    "symbol": "XAUUSD",
    "direction": "buy",
    "entry": 2600,
    "stop_loss": 2595,
    "take_profit": 2620,
    "quantity": 2,
    "exit_price": 2620,
}


# Isolated development environment

@pytest.fixture(autouse=True)
def cloud_environment(monkeypatch):

    monkeypatch.delenv("RENDER", raising=False)

    monkeypatch.delenv(
        "RENDER_EXTERNAL_URL",
        raising=False,
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_DATABASE_URL",
        raising=False,
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_ORIGIN",
        raising=False,
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "development",
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "1",
    )


# Temporary frontend build

@pytest.fixture
def frontend_directory(tmp_path):

    directory = tmp_path / "dist"

    directory.mkdir()

    (directory / "index.html").write_text(
        "<html><body>Trading Journal</body></html>",
        encoding="utf-8",
    )

    assets = directory / "assets"

    assets.mkdir()

    (assets / "sample.js").write_text(
        "console.log('Trading Journal');",
        encoding="utf-8",
    )

    return directory


# Temporary database and cloud application

@pytest.fixture
def client(
    tmp_path,
    monkeypatch,
    frontend_directory,
):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "cloud_test.db",
    )

    with TestClient(
        create_cloud_app(frontend_directory),
        base_url=LOCAL_ORIGIN,
        headers={
            "Origin": LOCAL_ORIGIN,
            "X-CSRF-Protection": "1",
        },
    ) as test_client:

        yield test_client


# Frontend routing

def test_frontend_index(client):

    response = client.get("/")

    assert response.status_code == 200

    assert "Trading Journal" in response.text

    assert response.headers[
        "X-Frame-Options"
    ] == "DENY"

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert "default-src 'self'" in response.headers[
        "Content-Security-Policy"
    ]

    assert response.headers[
        "Cache-Control"
    ] == "no-store"

    assert "Strict-Transport-Security" not in (
        response.headers
    )


def test_frontend_static_assets(client):

    response = client.get("/assets/sample.js")

    assert response.status_code == 200

    assert "console.log" in response.text

    assert "javascript" in response.headers[
        "Content-Type"
    ]


def test_missing_frontend_and_api_routes(client):

    assert client.get(
        "/missing-file"
    ).status_code == 404

    response = client.get("/api/missing")

    assert response.status_code == 404

    assert response.json()["detail"] == "Not Found"

    assert client.get(
        "/auth/me"
    ).status_code == 404


# Public API routing

def test_public_api_routes(client):

    response = client.get("/api/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy"
    }

    assert client.get(
        "/api"
    ).status_code == 200

    assert client.get(
        "/api/"
    ).status_code == 200

    assert response.headers[
        "Cache-Control"
    ] == "no-store"


# Private API routing

def test_private_routes_require_authentication(client):

    for path in (
        "/api/trades",
        "/api/auth/me",
        "/api/analytics/summary",
    ):

        response = client.get(path)

        assert response.status_code == 401


# Prevent incorrect redirects

def test_no_unprefixed_api_redirect(client):

    response = client.get(
        "/api/health/",
        follow_redirects=False,
    )

    assert response.status_code == 404

    assert "Location" not in response.headers


# Authentication and trading operations

def test_cloud_authentication_and_trade_flow(client):

    registered = client.post(
        "/api/auth/register",
        json={
            "username": "cloud_user",
            "email": "cloud@example.com",
            "password": TEST_PASSWORD,
        },
    )

    assert registered.status_code == 201

    assert "password_hash" not in registered.json()

    login = client.post(
        "/api/auth/login",
        json={
            "username": "cloud_user",
            "password": TEST_PASSWORD,
        },
    )

    assert login.status_code == 200

    cookie = login.headers["Set-Cookie"].lower()

    assert "httponly" in cookie

    assert "samesite=strict" in cookie

    assert client.get(
        "/api/auth/me"
    ).status_code == 200

    created = client.post(
        "/api/trades",
        json=SAMPLE_TRADE,
    )

    assert created.status_code == 201

    assert created.json()["profit_loss"] == 40

    trades = client.get("/api/trades")

    assert trades.status_code == 200

    assert len(trades.json()) == 1

    summary = client.get(
        "/api/analytics/summary"
    )

    assert summary.status_code == 200

    assert summary.json()["net_profit"] == 40

    export = client.get(
        "/api/trades/export"
    )

    assert export.status_code == 200

    assert "text/csv" in export.headers[
        "Content-Type"
    ]

    assert "XAUUSD" in export.text

    logout = client.post("/api/auth/logout")

    assert logout.status_code == 204

    assert client.get(
        "/api/trades"
    ).status_code == 401


# Authentication validation redaction

def test_invalid_authentication_values_are_redacted(client):

    sensitive_value = "private-test-value"

    response = client.post(
        "/api/auth/login",
        json={
            "password": sensitive_value,
            "unexpected": sensitive_value,
        },
    )

    assert response.status_code == 422

    assert sensitive_value not in response.text

    assert response.json() == {
        "detail": "Invalid authentication request."
    }


# Preserve the stricter authentication limit

def test_authentication_request_size_limit(client):

    response = client.post(
        "/api/auth/login",
        content=b"x" * (
            MAX_AUTH_REQUEST_BYTES + 1
        ),
        headers={
            "Content-Type": "application/json"
        },
    )

    assert response.status_code == 413

    assert response.headers[
        "Cache-Control"
    ] == "no-store"


def test_authentication_requires_json(client):

    response = client.post(
        "/api/auth/login",
        content="invalid",
        headers={
            "Content-Type": "text/plain"
        },
    )

    assert response.status_code == 415


# General cloud request-size limit

def test_general_request_size_limit(client):

    response = client.post(
        "/api/calculator/position-size",
        content=b"x" * (
            MAX_REQUEST_BODY_BYTES + 1
        ),
        headers={
            "Content-Type": "application/json"
        },
    )

    assert response.status_code == 413

    assert response.json() == {
        "detail": "Request body is too large."
    }

    assert response.headers[
        "Cache-Control"
    ] == "no-store"

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"


# Invalid declared request sizes

@pytest.mark.parametrize(
    "content_length",
    ["invalid", "-1"],
)
def test_invalid_content_length(
    client,
    content_length,
):

    response = client.post(
        "/api/calculator/position-size",
        content=b"",
        headers={
            "Content-Length": content_length
        },
    )

    assert response.status_code == 400


# Direct ASGI helper for streamed requests

def run_streamed_request(
    frontend_directory,
    messages,
):

    async def echo_app(scope, receive, send):

        request = await receive()

        response = JSONResponse({
            "size": len(request["body"]),
            "path": scope["path"],
        })

        await response(
            scope,
            receive,
            send,
        )

    gateway = CloudGateway(
        api_app=echo_app,
        frontend_directory=frontend_directory,
        production=False,
    )

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/echo",
        "headers": [],
        "query_string": b"",
        "http_version": "1.1",
    }

    incoming = iter(messages)

    outgoing = []

    async def receive():

        return next(incoming)

    async def send(message):

        outgoing.append(message)

    asyncio.run(
        gateway(
            scope,
            receive,
            send,
        )
    )

    return outgoing


# Reject oversized streamed requests

def test_streamed_request_limit(frontend_directory):

    responses = run_streamed_request(
        frontend_directory,
        [
            {
                "type": "http.request",
                "body": b"x" * MAX_REQUEST_BODY_BYTES,
                "more_body": True,
            },
            {
                "type": "http.request",
                "body": b"x",
                "more_body": False,
            },
        ],
    )

    assert responses[0]["status"] == 413


# Accept a request exactly at the limit

def test_exact_request_size_limit(frontend_directory):

    half_size = MAX_REQUEST_BODY_BYTES // 2

    responses = run_streamed_request(
        frontend_directory,
        [
            {
                "type": "http.request",
                "body": b"x" * half_size,
                "more_body": True,
            },
            {
                "type": "http.request",
                "body": b"x" * half_size,
                "more_body": False,
            },
        ],
    )

    assert responses[0]["status"] == 200

    assert b'"size":1048576' in responses[1]["body"]

    assert b'"/echo"' in responses[1]["body"]


# Handle interrupted client uploads

def test_disconnected_request(frontend_directory):

    responses = run_streamed_request(
        frontend_directory,
        [
            {
                "type": "http.request",
                "body": b"partial",
                "more_body": True,
            },
            {
                "type": "http.disconnect",
            },
        ],
    )

    assert responses == []


# Reject unsupported WebSocket connections

def test_websocket_connections_rejected(client):

    with pytest.raises(
        WebSocketDisconnect
    ) as error:

        with client.websocket_connect("/api/ws"):

            pass

    assert error.value.code == 1008


# Forwarded headers must not bypass application limits

def test_forwarded_headers_do_not_bypass_limits(client):

    for attempt in range(
        rate_limiter.REGISTER_IP_LIMIT + 1
    ):

        response = client.post(
            "/api/auth/register",
            json={
                "username": "rate_test_user",
                "email": "rate@example.com",
                "password": TEST_PASSWORD,
            },
            headers={
                "X-Forwarded-For": (
                    f"192.0.2.{attempt + 1}"
                ),
                "X-Real-IP": (
                    f"192.0.2.{attempt + 1}"
                ),
            },
        )

        if attempt == 0:

            assert response.status_code == 201

        elif attempt < rate_limiter.REGISTER_IP_LIMIT:

            assert response.status_code == 409

        else:

            assert response.status_code == 429

            assert "Retry-After" in response.headers


# Require explicit local development mode

def test_local_development_requires_opt_in(monkeypatch):

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0",
    )

    with pytest.raises(ConfigurationError):

        configure_cloud_environment()


# Render must use production mode

def test_render_rejects_development(monkeypatch):

    monkeypatch.setenv("RENDER", "true")

    with pytest.raises(
        ConfigurationError,
        match="Render requires production mode",
    ):

        configure_cloud_environment()


# Production requires PostgreSQL

def test_production_requires_postgresql(monkeypatch):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "production",
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0",
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://journal.example.com",
    )

    with pytest.raises(
        ConfigurationError,
        match="requires PostgreSQL",
    ):

        configure_cloud_environment()


# Simulated production configuration

@pytest.fixture
def production_environment(monkeypatch):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "production",
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0",
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_DATABASE_URL",
        TEST_DATABASE_URL,
    )


# Automatically determine the Render origin

def test_render_external_origin(
    monkeypatch,
    production_environment,
):

    monkeypatch.setenv("RENDER", "true")

    monkeypatch.setenv(
        "RENDER_EXTERNAL_URL",
        "https://journal.example.com",
    )

    assert configure_cloud_environment() is True

    import os

    assert os.environ[
        "TRADING_JOURNAL_ORIGIN"
    ] == "https://journal.example.com"


# Preserve explicitly configured origins

def test_explicit_render_origin(
    monkeypatch,
    production_environment,
):

    import os

    monkeypatch.setenv("RENDER", "true")

    monkeypatch.setenv(
        "RENDER_EXTERNAL_URL",
        "https://render.example.com",
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://journal.example.com",
    )

    assert configure_cloud_environment() is True

    assert os.environ[
        "TRADING_JOURNAL_ORIGIN"
    ] == "https://journal.example.com"


# Production requires a valid HTTPS origin

def test_production_requires_https_origin(
    production_environment,
):

    with pytest.raises(ConfigurationError):

        configure_cloud_environment()


# Production security headers and documentation restrictions

def test_production_security_headers(
    monkeypatch,
    frontend_directory,
    production_environment,
):

    import api

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://journal.example.com",
    )

    # No real database connections during this test.

    monkeypatch.setattr(
        api,
        "initialize_database",
        lambda: None,
    )

    monkeypatch.setattr(
        api,
        "initialize_sessions",
        lambda: None,
    )

    monkeypatch.setattr(
        api,
        "initialize_rate_limits",
        lambda: None,
    )

    with TestClient(
        create_cloud_app(frontend_directory),
        base_url="https://journal.example.com",
    ) as production_client:

        for path in ("/", "/api/health"):

            response = production_client.get(path)

            assert response.status_code == 200

            assert response.headers[
                "Strict-Transport-Security"
            ] == "max-age=31536000"

            assert response.headers[
                "Cache-Control"
            ] == "no-store"

        for path in (
            "/api/docs",
            "/api/redoc",
            "/api/openapi.json",
        ):

            assert production_client.get(
                path
            ).status_code == 404


# Require a frontend build

def test_missing_frontend_build(tmp_path):

    with pytest.raises(
        ConfigurationError,
        match="Frontend build not found",
    ):

        create_cloud_app(
            tmp_path / "missing-dist"
        )