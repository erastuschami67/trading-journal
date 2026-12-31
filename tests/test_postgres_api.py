import csv
import io
import os

from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

import auth_api
import rate_limiter
import sessions

from api import create_app
from postgres_database import connect_postgres
from postgres_schema import initialize_postgres_schema


TEST_PASSWORD = "TemporaryPostgresPassword123!"

HEADERS = {
    "Origin": "https://testserver",
    "X-CSRF-Protection": "1",
}

SAMPLE_TRADE = {
    "symbol": "XAUUSD",
    "direction": "buy",
    "entry": 2600,
    "stop_loss": 2595,
    "take_profit": 2620,
    "quantity": 2,
    "exit_price": 2620,
}


# Configure an isolated PostgreSQL application

@pytest.fixture
def postgres_app(monkeypatch):

    url = os.getenv(
        "TRADING_JOURNAL_TEST_POSTGRES_URL",
        ""
    ).strip()

    if not url:

        pytest.skip(
            "Local PostgreSQL test URL is not configured."
        )

    parameters = conninfo_to_dict(url)

    if (
        parameters.get("host")
        not in ("localhost", "127.0.0.1", "::1")
        or parameters.get("hostaddr")
        or parameters.get("dbname") != "journal_test"
        or parameters.get("sslmode") != "disable"
    ):

        pytest.fail(
            "API tests require a dedicated local "
            "journal_test database."
        )

    monkeypatch.setenv(
        "TRADING_JOURNAL_DATABASE_URL",
        url
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "development"
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0"
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://testserver"
    )

    with connect_postgres() as connection:

        actual_database = connection.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        assert actual_database == "journal_test"

    initialize_postgres_schema()

    identifier = uuid4().hex

    usernames = (
        f"api_a_{identifier[:16]}",
        f"api_b_{identifier[:16]}",
    )

    # Assign an isolated documentation-range test IP.

    test_ip = (
        f"2001:db8::{identifier[:4]}:"
        f"{identifier[4:8]}:"
        f"{identifier[8:12]}:"
        f"{identifier[12:16]}"
    )

    monkeypatch.setattr(
        auth_api,
        "get_client_ip",
        lambda request: test_ip
    )

    try:

        yield create_app(), usernames

    finally:

        with connect_postgres() as connection:

            for username in usernames:

                connection.execute("""
                    DELETE FROM trades
                    WHERE user_id IN (
                        SELECT id
                        FROM users
                        WHERE username = %s
                    )
                """, (username,))

                connection.execute("""
                    DELETE FROM users
                    WHERE username = %s
                """, (username,))

                connection.execute("""
                    DELETE FROM auth_attempts
                    WHERE key_hash = %s
                """, (
                    rate_limiter.hash_identifier(
                        username
                    ),
                ))

            connection.execute("""
                DELETE FROM auth_attempts
                WHERE key_hash = %s
            """, (
                rate_limiter.hash_identifier(
                    rate_limiter.normalize_ip(test_ip)
                ),
            ))


# Create a secure test client

def make_client(app):

    return TestClient(
        app,
        base_url="https://testserver",
        headers=HEADERS,
    )


# Register a test account

def register(client, username):

    response = client.post(
        "/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 201, response.text

    return response.json()


# Log in to a test account

def login(client, username):

    response = client.post(
        "/auth/login",
        json={
            "username": username,
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 200, response.text

    return response


# Create and retrieve a sample trade

def add_trade(client):

    response = client.post(
        "/trades",
        json=SAMPLE_TRADE,
    )

    assert response.status_code == 201, response.text

    trades = client.get("/trades").json()

    return trades[0]["id"]


# Verify public health and private access

def test_postgres_health_and_private_access(postgres_app):

    app, _ = postgres_app

    with make_client(app) as client:

        assert client.get("/health").status_code == 200

        assert client.get("/trades").status_code == 401

        assert client.get("/auth/me").status_code == 401

        assert client.get(
            "/analytics/summary"
        ).status_code == 401


# Verify registration, login and duplicate protection

def test_postgres_registration_and_login(postgres_app):

    app, usernames = postgres_app

    username = usernames[0]

    with make_client(app) as client:

        user = register(client, username)

        assert "password_hash" not in user

        duplicate = client.post(
            "/auth/register",
            json={
                "username": username.upper(),
                "email": f"{username}@example.com",
                "password": TEST_PASSWORD,
            }
        )

        assert duplicate.status_code == 409

        response = login(client, username.upper())

        cookie = response.headers["set-cookie"].lower()

        assert "httponly" in cookie
        assert "secure" in cookie
        assert "samesite=strict" in cookie

        current_user = client.get("/auth/me")

        assert current_user.status_code == 200

        assert current_user.json()["id"] == user["id"]

        assert "password_hash" not in current_user.json()


# Verify trade operations, analytics and CSV export

def test_postgres_trade_workflow(postgres_app):

    app, usernames = postgres_app

    with make_client(app) as client:

        register(client, usernames[0])

        login(client, usernames[0])

        trade_id = add_trade(client)

        trade = client.get(
            f"/trades/{trade_id}"
        ).json()

        assert trade["symbol"] == "XAUUSD"

        assert trade["profit_loss"] == pytest.approx(40)

        summary = client.get(
            "/analytics/summary"
        ).json()

        assert summary["total_trades"] == 1

        assert summary["net_profit"] == pytest.approx(40)

        equity = client.get(
            "/analytics/equity-curve"
        ).json()

        assert equity["equity_curve"] == [0, 40]

        export = client.get("/trades/export")

        assert export.status_code == 200

        rows = list(
            csv.DictReader(
                io.StringIO(
                    export.content.decode("utf-8-sig")
                )
            )
        )

        assert len(rows) == 1

        assert rows[0]["symbol"] == "XAUUSD"

        updated = client.put(
            f"/trades/{trade_id}",
            json={
                **SAMPLE_TRADE,
                "exit_price": 2630,
            }
        )

        assert updated.status_code == 200

        assert updated.json()["profit_loss"] == (
            pytest.approx(60)
        )

        deleted = client.delete(
            f"/trades/{trade_id}"
        )

        assert deleted.status_code == 200

        assert client.get("/trades").json() == []


# Verify cross-account protection and CSRF validation

def test_postgres_account_isolation(postgres_app):

    app, usernames = postgres_app

    with make_client(app) as alice:

        with make_client(app) as bob:

            register(alice, usernames[0])

            register(bob, usernames[1])

            login(alice, usernames[0])

            login(bob, usernames[1])

            trade_id = add_trade(alice)

            assert bob.get("/trades").json() == []

            assert bob.get(
                f"/trades/{trade_id}"
            ).status_code == 404

            assert bob.put(
                f"/trades/{trade_id}",
                json=SAMPLE_TRADE,
            ).status_code == 404

            assert bob.delete(
                f"/trades/{trade_id}"
            ).status_code == 404

            assert bob.post(
                "/trades/export",
                json={"trade_ids": [trade_id]},
            ).status_code == 409

            assert alice.post(
                "/trades",
                json=SAMPLE_TRADE,
                headers={
                    "X-CSRF-Protection": "0"
                }
            ).status_code == 403

            assert len(alice.get("/trades").json()) == 1


# Verify login and logout across multiple devices

def test_postgres_logout_and_logout_all(postgres_app):

    app, usernames = postgres_app

    with make_client(app) as first:

        with make_client(app) as second:

            register(first, usernames[0])

            login(first, usernames[0])

            login(second, usernames[0])

            assert first.post(
                "/auth/logout"
            ).status_code == 204

            assert first.get(
                "/auth/me"
            ).status_code == 401

            assert second.get(
                "/auth/me"
            ).status_code == 200

            login(first, usernames[0])

            assert first.post(
                "/auth/logout-all"
            ).status_code == 204

            assert first.get(
                "/auth/me"
            ).status_code == 401

            assert second.get(
                "/auth/me"
            ).status_code == 401


# Verify data survives application restart

def test_postgres_application_restart(postgres_app):

    app, usernames = postgres_app

    with make_client(app) as first:

        register(first, usernames[0])

        login(first, usernames[0])

        add_trade(first)

    # Start a fresh application instance.

    with make_client(create_app()) as second:

        login(second, usernames[0])

        trades = second.get("/trades").json()

        assert len(trades) == 1

        assert trades[0]["profit_loss"] == (
            pytest.approx(40)
        )


# Verify authentication rate limiting at API level

def test_postgres_api_rate_limiting(
    postgres_app,
    monkeypatch,
):

    app, usernames = postgres_app

    monkeypatch.setattr(
        rate_limiter,
        "LOGIN_USERNAME_LIMIT",
        2
    )

    with make_client(app) as client:

        register(client, usernames[0])

        for _ in range(2):

            response = client.post(
                "/auth/login",
                json={
                    "username": usernames[0],
                    "password": "IncorrectPassword",
                }
            )

            assert response.status_code == 401

        blocked = client.post(
            "/auth/login",
            json={
                "username": usernames[0],
                "password": TEST_PASSWORD,
            }
        )

        assert blocked.status_code == 429

        assert int(blocked.headers["Retry-After"]) > 0

        assert client.get("/auth/me").status_code == 401


# Verify expired sessions cannot access private resources

def test_postgres_expired_session(postgres_app):

    app, usernames = postgres_app

    with make_client(app) as client:

        register(client, usernames[0])

        login(client, usernames[0])

        token = client.cookies.get(
            sessions.SESSION_COOKIE_NAME
        )

        assert token is not None

        token_hash = sessions.hash_token(token)

        with connect_postgres() as connection:

            connection.execute("""
                UPDATE sessions
                SET expires_at = 0
                WHERE token_hash = %s
            """, (token_hash,))

        assert client.get(
            "/auth/me"
        ).status_code == 401

        assert client.get(
            "/trades"
        ).status_code == 401