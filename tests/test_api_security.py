import csv
import io

import pytest

from contextlib import closing

from fastapi.testclient import TestClient

import database
import sessions

from api import create_app

from trade import Trade


TEST_PASSWORD = "TemporaryDemoPassword123!"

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


@pytest.fixture
def isolated_app(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "security_test.db"
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        raising=False
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://testserver"
    )

    return create_app()


def register_and_login(client, username):

    response = client.post(
        "/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 201

    response = client.post(
        "/auth/login",
        json={
            "username": username,
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 200


@pytest.fixture
def accounts(isolated_app):

    with TestClient(
        isolated_app,
        base_url="https://testserver",
        headers=HEADERS
    ) as alice:

        with TestClient(
            isolated_app,
            base_url="https://testserver",
            headers=HEADERS
        ) as bob:

            register_and_login(
                alice,
                "alice"
            )

            register_and_login(
                bob,
                "bob"
            )

            yield alice, bob


def create_owned_trade(
    client,
    symbol="XAUUSD",
    exit_price=2620
):

    response = client.post(
        "/trades",
        json={
            **SAMPLE_TRADE,
            "symbol": symbol,
            "exit_price": exit_price,
        }
    )

    assert response.status_code == 201

    trades = client.get("/trades").json()

    return trades[0]["id"]


def read_csv(response):

    return list(
        csv.DictReader(
            io.StringIO(
                response.content.decode("utf-8-sig")
            )
        )
    )


# Unauthenticated access tests

@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("GET", "/trades", None),
        ("GET", "/trades/1", None),
        ("POST", "/trades", SAMPLE_TRADE),
        ("PUT", "/trades/1", SAMPLE_TRADE),
        ("DELETE", "/trades/1", None),
        ("GET", "/trades/export", None),
        ("POST", "/trades/export", {"trade_ids": [1]}),
        ("GET", "/analytics/summary", None),
        ("GET", "/analytics/advanced", None),
        ("GET", "/analytics/equity-curve", None),
        ("GET", "/analytics/symbol/XAUUSD", None),
        ("GET", "/auth/me", None),
    ],
)
def test_unauthenticated_access(
    isolated_app,
    method,
    path,
    payload
):

    with TestClient(
        isolated_app,
        base_url="https://testserver",
        headers=HEADERS
    ) as client:

        response = client.request(
            method,
            path,
            json=payload
        )

        assert response.status_code == 401


# Trade list isolation

def test_private_trade_list(accounts):

    alice, bob = accounts

    create_owned_trade(alice)

    create_owned_trade(
        bob,
        symbol="ETHUSDT"
    )

    alice_trades = alice.get("/trades").json()

    bob_trades = bob.get("/trades").json()

    assert len(alice_trades) == 1

    assert len(bob_trades) == 1

    assert alice_trades[0]["symbol"] == "XAUUSD"

    assert bob_trades[0]["symbol"] == "ETHUSDT"


# Cross-account trade retrieval

def test_cross_account_read_denied(accounts):

    alice, bob = accounts

    trade_id = create_owned_trade(alice)

    response = bob.get(
        f"/trades/{trade_id}"
    )

    assert response.status_code == 404


# Cross-account trade modification

def test_cross_account_update_denied(accounts):

    alice, bob = accounts

    trade_id = create_owned_trade(alice)

    response = bob.put(
        f"/trades/{trade_id}",
        json={
            **SAMPLE_TRADE,
            "exit_price": 2630,
        }
    )

    assert response.status_code == 404

    original = alice.get(
        f"/trades/{trade_id}"
    ).json()

    assert original["exit_price"] == 2620


# Cross-account trade deletion

def test_cross_account_delete_denied(accounts):

    alice, bob = accounts

    trade_id = create_owned_trade(alice)

    response = bob.delete(
        f"/trades/{trade_id}"
    )

    assert response.status_code == 404

    assert alice.get(
        f"/trades/{trade_id}"
    ).status_code == 200


# Private analytics

def test_private_analytics(accounts):

    alice, bob = accounts

    create_owned_trade(alice)

    create_owned_trade(
        bob,
        exit_price=2595
    )

    alice_summary = alice.get(
        "/analytics/summary"
    ).json()

    bob_summary = bob.get(
        "/analytics/summary"
    ).json()

    assert alice_summary["total_trades"] == 1

    assert bob_summary["total_trades"] == 1

    assert alice_summary["net_profit"] == 40

    assert bob_summary["net_profit"] == -10

    alice_advanced = alice.get(
        "/analytics/advanced"
    ).json()

    bob_advanced = bob.get(
        "/analytics/advanced"
    ).json()

    assert alice_advanced["equity_curve"] == [
        0, 40
    ]

    assert bob_advanced["equity_curve"] == [
        0, -10
    ]

    assert alice.get(
        "/analytics/equity-curve"
    ).json() == {
        "equity_curve": [0, 40]
    }

    assert bob.get(
        "/analytics/equity-curve"
    ).json() == {
        "equity_curve": [0, -10]
    }

    assert alice.get(
        "/analytics/symbol/XAUUSD"
    ).json()["net_profit"] == 40

    assert bob.get(
        "/analytics/symbol/XAUUSD"
    ).json()["net_profit"] == -10


# Private CSV downloads

def test_private_csv_export(accounts):

    alice, bob = accounts

    create_owned_trade(alice)

    create_owned_trade(
        bob,
        symbol="ETHUSDT"
    )

    response = bob.get(
        "/trades/export"
    )

    assert response.status_code == 200

    rows = read_csv(response)

    assert len(rows) == 1

    assert rows[0]["symbol"] == "ETHUSDT"


# Reject another user's trade ID in filtered exports

def test_cross_account_export_denied(accounts):

    alice, bob = accounts

    alice_trade_id = create_owned_trade(alice)

    bob_trade_id = create_owned_trade(
        bob,
        symbol="ETHUSDT"
    )

    response = bob.post(
        "/trades/export",
        json={
            "trade_ids": [
                bob_trade_id,
                alice_trade_id,
            ],
        }
    )

    assert response.status_code == 409

    assert not response.headers[
        "content-type"
    ].startswith("text/csv")


# Reject attempted ownership manipulation

def test_trade_owner_injection_denied(accounts):

    alice, bob = accounts

    bob_id = bob.get("/auth/me").json()["id"]

    response = alice.post(
        "/trades",
        json={
            **SAMPLE_TRADE,
            "user_id": bob_id,
        }
    )

    assert response.status_code == 422

    assert alice.get("/trades").json() == []

    assert bob.get("/trades").json() == []


# Historical unassigned trades remain private

def test_legacy_trades_not_exposed(accounts):

    alice, bob = accounts

    trade = Trade(
        symbol="XAUUSD",
        direction="buy",
        entry=2600,
        stop_loss=2595,
        take_profit=2620,
        quantity=2,
    )

    database.save_trade(
        trade,
        2620
    )

    assert len(database.get_trades()) == 1

    assert alice.get("/trades").json() == []

    assert bob.get("/trades").json() == []

    assert alice.get(
        "/analytics/summary"
    ).json()["total_trades"] == 0

    assert read_csv(
        alice.get("/trades/export")
    ) == []


# Reject mutation without CSRF header

def test_protected_mutation_requires_csrf(accounts):

    alice, _ = accounts

    alice.headers.pop(
        "X-CSRF-Protection"
    )

    response = alice.post(
        "/trades",
        json=SAMPLE_TRADE
    )

    assert response.status_code == 403

    assert alice.get("/trades").json() == []


# Reject requests from untrusted origins

def test_untrusted_origin_mutation(accounts):

    alice, _ = accounts

    response = alice.post(
        "/trades",
        json=SAMPLE_TRADE,
        headers={
            "Origin": "https://untrusted.example",
        }
    )

    assert response.status_code == 403

    assert alice.get("/trades").json() == []


# Logout blocks protected access

def test_logout_blocks_private_access(accounts):

    alice, _ = accounts

    create_owned_trade(alice)

    response = alice.post(
        "/auth/logout"
    )

    assert response.status_code == 204

    assert alice.get(
        "/trades"
    ).status_code == 401


# Authentication validation must not echo passwords

def test_sensitive_validation_error_redacted(
    isolated_app
):

    secret = "SensitiveTestPassword123!"

    with TestClient(
        isolated_app,
        base_url="https://testserver",
        headers=HEADERS
    ) as client:

        response = client.post(
            "/auth/login",
            json={
                "username": "alice",
                "password": {
                    "invalid": secret,
                },
            }
        )

        assert response.status_code == 422

        assert secret not in response.text


# Health endpoint remains public

def test_public_health_endpoint(isolated_app):

    with TestClient(
        isolated_app
    ) as client:

        response = client.get("/health")

        assert response.status_code == 200


# Reject untrusted CORS preflight requests

def test_untrusted_cors_preflight(isolated_app):

    with TestClient(
        isolated_app
    ) as client:

        response = client.options(
            "/trades",
            headers={
                "Origin": "https://untrusted.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers":
                    "X-CSRF-Protection",
            }
        )

        assert response.status_code == 400

        assert (
            "access-control-allow-origin"
            not in response.headers
        )


# Expired sessions cannot access private data

def test_expired_session_denied(accounts):

    alice, _ = accounts

    token = alice.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    with closing(database.connect()) as conn, conn:

        conn.execute("""
            UPDATE sessions
            SET expires_at = 0
            WHERE token_hash = ?
        """, (
            sessions.hash_token(token),
        ))

    assert alice.get(
        "/trades"
    ).status_code == 401


# HTTP security header tests

@pytest.mark.parametrize(
    "method,path,payload,expected_status",
    [
        ("GET", "/health", None, 200),
        ("GET", "/auth/me", None, 401),
        ("GET", "/nonexistent", None, 404),
        ("POST", "/auth/login", {}, 422),
        ("GET", "/trades", None, 401),
    ],
)
def test_security_response_headers(
    isolated_app,
    method,
    path,
    payload,
    expected_status
):

    with TestClient(
        isolated_app,
        base_url="https://testserver",
        headers=HEADERS
    ) as client:

        response = client.request(
            method,
            path,
            json=payload
        )

        assert response.status_code == expected_status

        assert response.headers["cache-control"] == "no-store"

        assert response.headers["x-content-type-options"] == "nosniff"

        assert response.headers["x-frame-options"] == "DENY"

        assert response.headers["referrer-policy"] == "no-referrer"

        assert response.headers["permissions-policy"] == (
            "camera=(), microphone=(), geolocation=()"
        )