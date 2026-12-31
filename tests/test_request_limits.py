import asyncio
import json

import pytest

from fastapi.testclient import TestClient

import database

from api import create_app

from request_limits import (
    AuthenticationRequestLimitMiddleware,
    MAX_AUTH_REQUEST_BYTES,
)


HEADERS = {
    "Origin": "https://testserver",
    "X-CSRF-Protection": "1",
}

TEST_PASSWORD = "TemporaryDemoPassword123!"


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "request_limits_test.db"
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://testserver"
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        raising=False
    )

    with TestClient(
        create_app(),
        base_url="https://testserver",
        headers=HEADERS
    ) as test_client:

        yield test_client


# Reject oversized authentication requests.

@pytest.mark.parametrize(
    "endpoint",
    [
        "/auth/login",
        "/auth/register",
    ],
)
def test_oversized_authentication_request(
    client,
    endpoint
):

    response = client.post(
        endpoint,
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "A" * MAX_AUTH_REQUEST_BYTES,
        }
    )

    assert response.status_code == 413

    assert response.json()["detail"] == (
        "Request body is too large."
    )

    assert response.headers["cache-control"] == "no-store"


# Reject unsupported or missing content types.

@pytest.mark.parametrize(
    "content_type",
    [
        "text/plain",
        "application/x-www-form-urlencoded",
        None,
    ],
)
def test_unsupported_content_type(
    client,
    content_type
):

    headers = {}

    if content_type is not None:

        headers["Content-Type"] = content_type

    response = client.post(
        "/auth/login",
        content=b"username=alice",
        headers=headers,
    )

    assert response.status_code == 415

    assert response.json()["detail"] == (
        "Unsupported request content type."
    )


# Normal registration and login remain functional.

def test_valid_authentication_requests(client):

    response = client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 201

    response = client.post(
        "/auth/login",
        json={
            "username": "alice",
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 200

    assert client.get("/auth/me").status_code == 200


# Requests exactly at the size limit are accepted.

def test_exact_request_size_limit(client):

    payload = json.dumps({
        "username": "unknown_user",
        "password": TEST_PASSWORD,
    }).encode("utf-8")

    payload += b" " * (
        MAX_AUTH_REQUEST_BYTES - len(payload)
    )

    response = client.post(
        "/auth/login",
        content=payload,
        headers={
            "Content-Type": "application/json; charset=utf-8",
        },
    )

    # Invalid credentials, not an oversized request.

    assert response.status_code == 401


# Public endpoints remain unaffected.

def test_public_endpoint_unaffected(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy"
    }


# Direct ASGI middleware test helper.

def run_middleware(messages):

    received = []

    sent = []

    queue = iter(messages)

    async def receive():

        return next(queue)

    async def send(message):

        sent.append(message)

    async def downstream(scope, receive, send):

        received.append(await receive())

        received.append(await receive())

    middleware = AuthenticationRequestLimitMiddleware(
        downstream
    )

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/auth/login",
        "headers": [
            (
                b"content-type",
                b"application/json",
            ),
        ],
    }

    asyncio.run(
        middleware(
            scope,
            receive,
            send,
        )
    )

    return received, sent


# Split request chunks are reconstructed correctly.

def test_streamed_request_body():

    messages = [
        {
            "type": "http.request",
            "body": b'{"username":',
            "more_body": True,
        },
        {
            "type": "http.request",
            "body": b'"alice"}',
            "more_body": False,
        },
        {
            "type": "http.disconnect",
        },
    ]

    received, sent = run_middleware(messages)

    assert received[0] == {
        "type": "http.request",
        "body": b'{"username":"alice"}',
        "more_body": False,
    }

    assert received[1]["type"] == "http.disconnect"

    assert sent == []


# Oversized streamed requests are rejected.

def test_oversized_streamed_request():

    messages = [
        {
            "type": "http.request",
            "body": b"A" * MAX_AUTH_REQUEST_BYTES,
            "more_body": True,
        },
        {
            "type": "http.request",
            "body": b"B",
            "more_body": False,
        },
    ]

    received, sent = run_middleware(messages)

    assert received == []

    assert sent[0]["type"] == "http.response.start"

    assert sent[0]["status"] == 413


# Disconnected requests must not reach authentication.

def test_disconnected_request():

    messages = [
        {
            "type": "http.request",
            "body": b'{"username":',
            "more_body": True,
        },
        {
            "type": "http.disconnect",
        },
    ]

    received, sent = run_middleware(messages)

    assert received == []

    assert sent == []


# Reject unexpected authentication fields.

@pytest.mark.parametrize(
    "endpoint",
    [
        "/auth/login",
        "/auth/register",
    ],
)
def test_unexpected_authentication_fields(
    client,
    endpoint
):

    payload = {
        "username": "alice",
        "password": TEST_PASSWORD,
        "is_admin": True,
    }

    if endpoint == "/auth/register":

        payload["email"] = "alice@example.com"

    response = client.post(
        endpoint,
        json=payload
    )

    assert response.status_code == 422

    assert response.json()["detail"] == (
        "Invalid authentication request."
    )


# Reject passwords exceeding the maximum length.

@pytest.mark.parametrize(
    "endpoint",
    [
        "/auth/login",
        "/auth/register",
    ],
)
def test_excessive_password_length(
    client,
    endpoint
):

    password = "A" * 129

    payload = {
        "username": "alice",
        "password": password,
    }

    if endpoint == "/auth/register":

        payload["email"] = "alice@example.com"

    response = client.post(
        endpoint,
        json=payload
    )

    assert response.status_code == 422

    assert password not in response.text

    assert response.json()["detail"] == (
        "Invalid authentication request."
    )


# Verify the maximum permitted password length.

def test_maximum_password_length(client):

    password = "Aa1!" * 32

    assert len(password) == 128

    response = client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": password,
        }
    )

    assert response.status_code == 201

    response = client.post(
        "/auth/login",
        json={
            "username": "alice",
            "password": password,
        }
    )

    assert response.status_code == 200