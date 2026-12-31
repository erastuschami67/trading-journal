import json
import secrets
import subprocess
import uuid

from http.cookiejar import CookieJar

from urllib.error import HTTPError

from urllib.request import (
    Request,
    build_opener,
    HTTPCookieProcessor,
    ProxyHandler,
)


BASE_URL = "http://127.0.0.1:5173"

PROJECT = f"trading-journal-smoke-{uuid.uuid4().hex[:8]}"

PASSWORD = secrets.token_urlsafe(24)

USERNAME = "smoke_test"

EMAIL = "smoke_test@example.com"


def compose(*args, capture_output=False, check=True):

    return subprocess.run(
        ["docker", "compose", "-p", PROJECT, *args],
        check=check,
        capture_output=capture_output,
        text=True,
    )


def request(
    opener,
    path,
    method="GET",
    payload=None,
    expected_status=200,
):

    headers = {
        "Origin": BASE_URL,
        "X-CSRF-Protection": "1",
    }

    body = None

    if payload is not None:

        body = json.dumps(payload).encode("utf-8")

        headers["Content-Type"] = "application/json"

    req = Request(
        BASE_URL + path,
        data=body,
        headers=headers,
        method=method,
    )

    try:

        response = opener.open(req, timeout=15)

    except HTTPError as error:

        response = error

    with response:

        assert response.status == expected_status, (
            f"{method} {path}: expected {expected_status}, "
            f"received {response.status}"
        )

        return response.headers, response.read()


def run_smoke_tests():

    opener = build_opener(
        ProxyHandler({}),
        HTTPCookieProcessor(CookieJar())
    )

    print("Building and starting isolated Docker stack...")

    compose(
        "up", "-d", "--build",
        "--wait", "--wait-timeout", "120"
    )

    # Verify frontend and security headers.

    headers, body = request(opener, "/")

    assert b'id="root"' in body

    assert headers["Content-Security-Policy"]

    assert headers["X-Content-Type-Options"] == "nosniff"

    print("Frontend and security headers: PASSED")

    # Verify backend through the reverse proxy.

    _, body = request(opener, "/api/health")

    assert json.loads(body)["status"] == "healthy"

    print("Backend health and reverse proxy: PASSED")

    # Verify both containers run without root privileges.

    for service in ("frontend", "backend"):

        result = compose(
            "exec", "-T", service, "id", "-u",
            capture_output=True
        )

        assert int(result.stdout.strip()) != 0

    print("Non-root container privileges: PASSED")

    # Verify unauthorized access is rejected.

    request(
        opener,
        "/api/trades",
        expected_status=401
    )

    print("Unauthenticated access protection: PASSED")

    # Register a fictional test account.

    request(
        opener,
        "/api/auth/register",
        method="POST",
        payload={
            "username": USERNAME,
            "email": EMAIL,
            "password": PASSWORD,
        },
        expected_status=201,
    )

    login_data = {
        "username": USERNAME,
        "password": PASSWORD,
    }

    request(
        opener,
        "/api/auth/login",
        method="POST",
        payload=login_data,
    )

    print("Registration and authentication: PASSED")

    # Create a fictional test trade.

    request(
        opener,
        "/api/trades",
        method="POST",
        payload={
            "symbol": "XAUUSD",
            "direction": "buy",
            "entry": 2600,
            "stop_loss": 2595,
            "take_profit": 2620,
            "quantity": 2,
            "exit_price": 2620,
        },
        expected_status=201,
    )

    _, body = request(opener, "/api/trades")

    trades = json.loads(body)

    assert len(trades) == 1

    assert trades[0]["profit_loss"] == 40

    print("Trade creation and retrieval: PASSED")

    # Verify analytics.

    _, body = request(
        opener,
        "/api/analytics/summary"
    )

    assert json.loads(body)["net_profit"] == 40

    print("Performance analytics: PASSED")

    # Verify CSV export.

    headers, body = request(
        opener,
        "/api/trades/export"
    )

    assert headers["Content-Type"].startswith("text/csv")

    assert b"XAUUSD" in body

    print("CSV export: PASSED")

    # Remove and recreate the containers without deleting
    # the isolated test database volume.

    compose("down")

    compose(
        "up", "-d",
        "--wait", "--wait-timeout", "120"
    )

    # Verify the account and trade survived recreation.

    request(
        opener,
        "/api/auth/login",
        method="POST",
        payload=login_data,
    )

    _, body = request(opener, "/api/trades")

    trades = json.loads(body)

    assert len(trades) == 1

    assert trades[0]["profit_loss"] == 40

    print("Database persistence: PASSED")

    # Verify global session revocation.

    request(
        opener,
        "/api/auth/logout-all",
        method="POST",
        expected_status=204,
    )

    request(
        opener,
        "/api/auth/me",
        expected_status=401,
    )

    print("Session revocation: PASSED")

    # Verify authentication event logging.

    result = compose(
        "logs", "--no-color", "backend",
        capture_output=True
    )

    assert "auth.login.success" in result.stdout

    assert "auth.logout_all.completed" in result.stdout

    assert PASSWORD not in result.stdout

    print("Authentication event logging: PASSED")

    print("\nAll Docker integration tests passed.")


if __name__ == "__main__":

    try:

        run_smoke_tests()

    except Exception:

        compose("logs", "--no-color", check=False)

        raise

    finally:

        # Delete only the randomly named smoke-test project
        # and its disposable test volume.

        compose("down", "--volumes")