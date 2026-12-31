from types import SimpleNamespace

import pytest

from fastapi import Request
from fastapi.testclient import TestClient

import auth
import database
import rate_limiter

from api import create_app
from auth_api import get_client_ip


TEST_PASSWORD = "TemporaryTestPassword123!"

REGISTER_DATA = {
    "username": "alice",
    "email": "alice@example.com",
    "password": TEST_PASSWORD,
}

LOGIN_DATA = {
    "username": "alice",
    "password": TEST_PASSWORD,
}

HEADERS = {
    "X-CSRF-Protection": "1",
    "Origin": "https://testserver",
}

START_TIME = 10000


@pytest.fixture
def app(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "test_rate_limit_api.db",
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        raising=False,
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://testserver",
    )

    return create_app()


@pytest.fixture
def client(app):

    with TestClient(
        app,
        base_url="https://testserver",
        headers=HEADERS,
    ) as test_client:

        yield test_client


@pytest.fixture
def registered_user(client):

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA,
    )

    assert response.status_code == 201

    return response.json()


def test_login_username_limit(
    client,
    registered_user,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        2,
    )

    for _ in range(2):

        response = client.post(
            "/auth/login",
            json={
                **LOGIN_DATA,
                "password": "IncorrectPassword",
            },
        )

        assert response.status_code == 401

    def unexpected_authentication(**kwargs):

        pytest.fail(
            "Blocked request reached password verification."
        )

    monkeypatch.setattr(
        auth,
        "authenticate_user",
        unexpected_authentication,
    )

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 429

    assert response.json()["detail"] == (
        "Too many authentication attempts. "
        "Please try again later."
    )

    assert int(response.headers["Retry-After"]) > 0

    assert response.headers["Cache-Control"] == "no-store"

    assert "set-cookie" not in response.headers

    assert client.get("/auth/me").status_code == 401


def test_login_ip_limit_across_usernames(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_IP_LIMIT",
        2,
    )

    for index in range(2):

        response = client.post(
            "/auth/login",
            json={
                "username": f"user{index}",
                "password": TEST_PASSWORD,
            },
        )

        assert response.status_code == 401

    response = client.post(
        "/auth/login",
        json={
            "username": "different_user",
            "password": TEST_PASSWORD,
        },
        headers={
            "X-Forwarded-For": "198.51.100.20",
        },
    )

    assert response.status_code == 429


def test_registration_rate_limit(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "REGISTER_IP_LIMIT",
        2,
    )

    first = client.post(
        "/auth/register",
        json=REGISTER_DATA,
    )

    assert first.status_code == 201

    duplicate = client.post(
        "/auth/register",
        json=REGISTER_DATA,
    )

    assert duplicate.status_code == 409

    def unexpected_registration(**kwargs):

        pytest.fail(
            "Blocked request reached account creation."
        )

    monkeypatch.setattr(
        auth,
        "register_user",
        unexpected_registration,
    )

    response = client.post(
        "/auth/register",
        json={
            **REGISTER_DATA,
            "username": "bob",
            "email": "bob@example.com",
        },
    )

    assert response.status_code == 429

    assert "Retry-After" in response.headers


def test_login_recovers_after_expiration(
    client,
    registered_user,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        1,
    )

    clock = SimpleNamespace(
        time=lambda: START_TIME
    )

    monkeypatch.setattr(
        rate_limiter,
        "time",
        clock,
    )

    response = client.post(
        "/auth/login",
        json={
            **LOGIN_DATA,
            "password": "IncorrectPassword",
        },
    )

    assert response.status_code == 401

    clock.time = lambda: (
        START_TIME + rate_limiter.WINDOW_SECONDS - 1
    )

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "1"

    clock.time = lambda: (
        START_TIME + rate_limiter.WINDOW_SECONDS
    )

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 200


def test_successful_login_counts_toward_limit(
    client,
    registered_user,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        1,
    )

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 200

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 429

    # Throttling does not revoke an existing session.

    assert client.get("/auth/me").status_code == 200


def test_registration_and_login_independent(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "REGISTER_IP_LIMIT",
        1,
    )

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA,
    )

    assert response.status_code == 201

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA,
    )

    assert response.status_code == 429

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 200


def test_csrf_rejection_does_not_consume_limit(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        1,
    )

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
        headers={
            "X-CSRF-Protection": "0",
        },
    )

    assert response.status_code == 403

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 401

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    assert response.status_code == 429


def test_missing_client_address():

    request = Request({
        "type": "http",
        "client": None,
    })

    assert get_client_ip(request) == "unknown"


def test_same_rate_limit_response_for_unknown_user(
    client,
    registered_user,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        1,
    )

    response = client.post(
        "/auth/login",
        json={
            **LOGIN_DATA,
            "password": "IncorrectPassword",
        },
    )

    assert response.status_code == 401

    response = client.post(
        "/auth/login",
        json={
            "username": "unknown_user",
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 401

    known = client.post(
        "/auth/login",
        json=LOGIN_DATA,
    )

    unknown = client.post(
        "/auth/login",
        json={
            "username": "unknown_user",
            "password": TEST_PASSWORD,
        },
    )

    assert known.status_code == 429
    assert unknown.status_code == 429

    assert known.json() == unknown.json()


def test_rate_limits_survive_app_restart(
    app,
    monkeypatch,
):

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        1,
    )

    with TestClient(
        app,
        base_url="https://testserver",
        headers=HEADERS,
    ) as first_client:

        response = first_client.post(
            "/auth/login",
            json=LOGIN_DATA,
        )

        assert response.status_code == 401

    # A fresh application instance uses the same database.

    with TestClient(
        create_app(),
        base_url="https://testserver",
        headers=HEADERS,
    ) as second_client:

        response = second_client.post(
            "/auth/login",
            json=LOGIN_DATA,
        )

        assert response.status_code == 429