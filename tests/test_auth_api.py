import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

import database
import sessions
import rate_limiter

from auth_api import router


TEST_PASSWORD = "TemporaryDemoPassword123!"

REGISTER_DATA = {
    "username": "alice",
    "email": "alice@example.com",
    "password": TEST_PASSWORD,
}

LOGIN_DATA = {
    "username": "alice",
    "password": TEST_PASSWORD,
}


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "auth_api_test.db"
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        raising=False
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://testserver"
    )

    database.initialize_database()

    sessions.initialize_sessions()

    rate_limiter.initialize_rate_limits()

    test_app = FastAPI()

    test_app.include_router(router)

    with TestClient(
        test_app,
        base_url="https://testserver",
        headers={
            "X-CSRF-Protection": "1",
            "Origin": "https://testserver",
        }
    ) as test_client:

        yield test_client


@pytest.fixture
def registered_user(client):

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA
    )

    assert response.status_code == 201

    return response.json()


def test_register_user(client):

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA
    )

    assert response.status_code == 201

    user = response.json()

    assert user["username"] == "alice"

    assert user["email"] == "alice@example.com"

    assert "password_hash" not in user

    assert "password" not in user


def test_duplicate_registration(
    client,
    registered_user
):

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA
    )

    assert response.status_code == 409


def test_registration_invalid_email(client):

    response = client.post(
        "/auth/register",
        json={
            **REGISTER_DATA,
            "email": "invalid-email",
        }
    )

    assert response.status_code == 422


def test_registration_short_password(client):

    response = client.post(
        "/auth/register",
        json={
            **REGISTER_DATA,
            "password": "short",
        }
    )

    assert response.status_code == 422


def test_successful_login(
    client,
    registered_user
):

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    assert response.status_code == 200

    assert response.json()["username"] == "alice"

    assert "password_hash" not in response.json()

    cookie = response.headers[
        "set-cookie"
    ].lower()

    assert "httponly" in cookie

    assert "secure" in cookie

    assert "samesite=strict" in cookie

    token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    assert token is not None

    assert token not in response.text


def test_incorrect_login(
    client,
    registered_user
):

    response = client.post(
        "/auth/login",
        json={
            **LOGIN_DATA,
            "password": "WrongPassword",
        }
    )

    assert response.status_code == 401

    assert response.json()["detail"] == (
        "Invalid username or password."
    )


def test_unknown_user_login(client):

    response = client.post(
        "/auth/login",
        json={
            "username": "unknown_user",
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 401

    assert response.json()["detail"] == (
        "Invalid username or password."
    )


def test_current_user_unauthenticated(client):

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_current_user_authenticated(
    client,
    registered_user
):

    login_response = client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    assert login_response.status_code == 200

    response = client.get("/auth/me")

    assert response.status_code == 200

    assert response.json()["id"] == (
        registered_user["id"]
    )

    assert response.json()["username"] == "alice"

    assert "password_hash" not in response.json()


def test_login_rotates_session(
    client,
    registered_user
):

    client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    first_token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    second_token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    assert first_token is not None

    assert second_token is not None

    assert first_token != second_token

    assert sessions.get_session_user(
        first_token
    ) is None

    assert sessions.get_session_user(
        second_token
    ) is not None


def test_logout(
    client,
    registered_user
):

    client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    response = client.post(
        "/auth/logout"
    )

    assert response.status_code == 204

    assert response.content == b""

    assert sessions.get_session_user(token) is None

    assert client.get(
        "/auth/me"
    ).status_code == 401


def test_missing_csrf_header(client):

    client.headers.pop(
        "X-CSRF-Protection"
    )

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA
    )

    assert response.status_code == 403


def test_untrusted_origin(client):

    response = client.post(
        "/auth/register",
        json=REGISTER_DATA,
        headers={
            "Origin": "https://untrusted.example",
        }
    )

    assert response.status_code == 403


def test_local_development_cookie(
    client,
    registered_user,
    monkeypatch
):

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "1"
    )

    response = client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    assert response.status_code == 200

    cookie = response.headers[
        "set-cookie"
    ].lower()

    assert "httponly" in cookie

    assert "samesite=strict" in cookie

    assert "; secure" not in cookie


def test_logout_without_session(client):

    response = client.post(
        "/auth/logout"
    )

    assert response.status_code == 204


# Global session revocation tests

def test_logout_all_revokes_account_sessions(
    client,
    registered_user
):

    login_response = client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    assert login_response.status_code == 200

    first_token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    second_token = sessions.create_session(
        registered_user["id"]
    )

    third_token = sessions.create_session(
        registered_user["id"]
    )

    # Create another account to verify isolation.

    other_account = client.post(
        "/auth/register",
        json={
            "username": "bob",
            "email": "bob@example.com",
            "password": TEST_PASSWORD,
        }
    )

    assert other_account.status_code == 201

    other_token = sessions.create_session(
        other_account.json()["id"]
    )

    response = client.post("/auth/logout-all")

    assert response.status_code == 204

    assert response.content == b""

    assert response.headers["cache-control"] == "no-store"

    assert sessions.get_session_user(first_token) is None

    assert sessions.get_session_user(second_token) is None

    assert sessions.get_session_user(third_token) is None

    assert sessions.get_session_user(other_token) is not None

    assert client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    ) is None

    assert client.get("/auth/me").status_code == 401


def test_logout_all_requires_authentication(client):

    response = client.post("/auth/logout-all")

    assert response.status_code == 401


def test_logout_all_requires_csrf(
    client,
    registered_user
):

    client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    client.headers.pop("X-CSRF-Protection")

    response = client.post("/auth/logout-all")

    assert response.status_code == 403

    assert sessions.get_session_user(token) is not None


def test_logout_all_rejects_untrusted_origin(
    client,
    registered_user
):

    client.post(
        "/auth/login",
        json=LOGIN_DATA
    )

    token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    response = client.post(
        "/auth/logout-all",
        headers={
            "Origin": "https://untrusted.example",
        }
    )

    assert response.status_code == 403

    assert sessions.get_session_user(token) is not None