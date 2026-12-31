import json
import secrets
import subprocess
import time
import uuid

from http.client import HTTPConnection

from http.cookiejar import CookieJar

from urllib.error import HTTPError, URLError

from urllib.request import (
    Request,
    build_opener,
    HTTPCookieProcessor,
    ProxyHandler,
)


IMAGE = "trading-journal-render:smoke"

IDENTIFIER = uuid.uuid4().hex[:8]

CONTAINER = (
    f"trading-journal-render-smoke-{IDENTIFIER}"
)

REFUSAL_CONTAINER = (
    f"trading-journal-render-refusal-{IDENTIFIER}"
)

BASE_URL = "http://127.0.0.1:8000"

PASSWORD = secrets.token_urlsafe(24)

USERNAME = "render_smoke"

EMAIL = "render_smoke@example.com"


# Docker command helper

def docker(*args, **kwargs):

    kwargs.setdefault("check", True)

    kwargs.setdefault("text", True)

    return subprocess.run(
        ["docker", *args],
        **kwargs,
    )


# HTTP request helper

def request(
    opener,
    path,
    method="GET",
    payload=None,
    expected_status=200,
    extra_headers=None,
):

    headers = {
        "Origin": BASE_URL,
        "X-CSRF-Protection": "1",
    }

    if extra_headers:

        headers.update(extra_headers)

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

        response = opener.open(
            req,
            timeout=20,
        )

    except HTTPError as error:

        response = error

    with response:

        assert response.status == expected_status, (
            f"{method} {path}: "
            f"expected {expected_status}, "
            f"received {response.status}"
        )

        return response.headers, response.read()


# Wait for the application to become healthy.

def wait_for_health(opener):

    deadline = time.monotonic() + 120

    while time.monotonic() < deadline:

        try:

            _, body = request(
                opener,
                "/api/health",
            )

            if json.loads(body)["status"] == "healthy":

                return

        except (
            URLError,
            TimeoutError,
            ConnectionError,
            AssertionError,
        ):

            pass

        time.sleep(2)

    raise RuntimeError(
        "Render smoke container failed to become healthy."
    )


# Verify production fails without a PostgreSQL URL.

def verify_production_guard():

    result = docker(
        "run",
        "--rm",
        "--name",
        REFUSAL_CONTAINER,
        IMAGE,
        capture_output=True,
        check=False,
        timeout=60,
    )

    assert result.returncode != 0

    assert (
        "Cloud production requires PostgreSQL"
        in result.stdout + result.stderr
    )

    print("Production database requirement: PASSED")


# Verify oversized requests are rejected.

def verify_request_size_limit():

    connection = HTTPConnection(
        "127.0.0.1",
        8000,
        timeout=15,
    )

    try:

        connection.putrequest(
            "POST",
            "/api/calculator/position-size",
        )

        connection.putheader(
            "Content-Type",
            "application/json",
        )

        connection.putheader(
            "Content-Length",
            str(1024 * 1024 + 1),
        )

        connection.endheaders()

        response = connection.getresponse()

        assert response.status == 413

        assert response.getheader(
            "Cache-Control"
        ) == "no-store"

        response.read()

    finally:

        connection.close()

    print("HTTP request size protection: PASSED")


# Main smoke test

def run_smoke_tests():

    print("Building Render deployment image...")

    docker(
        "build",
        "-f",
        "Dockerfile.render",
        "-t",
        IMAGE,
        ".",
    )

    verify_production_guard()

    opener = build_opener(
        ProxyHandler({}),
        HTTPCookieProcessor(CookieJar()),
    )

    print("Starting isolated Render test container...")

    docker(
        "run",
        "--rm",
        "-d",
        "--name",
        CONTAINER,
        "-p",
        "127.0.0.1:8000:10000",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges:true",
        "-e",
        "TRADING_JOURNAL_ENV=development",
        "-e",
        "TRADING_JOURNAL_LOCAL_DEV=1",
        IMAGE,
    )

    wait_for_health(opener)

    print("Cloud application health: PASSED")

    # Verify the container is not running as root.

    result = docker(
        "exec",
        CONTAINER,
        "id",
        "-u",
        capture_output=True,
    )

    assert int(result.stdout.strip()) != 0

    print("Non-root runtime: PASSED")

    # Verify frontend and security headers.

    headers, body = request(
        opener,
        "/",
    )

    assert b'id="root"' in body

    assert headers["Content-Security-Policy"]

    assert headers["X-Frame-Options"] == "DENY"

    assert headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    print("Frontend and security headers: PASSED")

    verify_request_size_limit()

    # Verify protected routes.

    request(
        opener,
        "/api/trades",
        expected_status=401,
    )

    print("Unauthenticated access protection: PASSED")

    # Register an isolated test account.

    registration_data = {
        "username": USERNAME,
        "email": EMAIL,
        "password": PASSWORD,
    }

    request(
        opener,
        "/api/auth/register",
        method="POST",
        payload=registration_data,
        expected_status=201,
    )

    # Changing forwarded headers must not bypass
    # the registration rate limit.

    for attempt in range(4):

        request(
            opener,
            "/api/auth/register",
            method="POST",
            payload=registration_data,
            expected_status=409,
            extra_headers={
                "X-Forwarded-For": (
                    f"192.0.2.{attempt + 1}"
                ),
            },
        )

    request(
        opener,
        "/api/auth/register",
        method="POST",
        payload=registration_data,
        expected_status=429,
        extra_headers={
            "X-Forwarded-For": "192.0.2.100",
        },
    )

    print("Forwarded-header rate limiting: PASSED")

    # Authenticate using the test account.

    headers, _ = request(
        opener,
        "/api/auth/login",
        method="POST",
        payload={
            "username": USERNAME,
            "password": PASSWORD,
        },
    )

    cookie = headers["Set-Cookie"].lower()

    assert "httponly" in cookie

    assert "samesite=strict" in cookie

    print("Authentication and session cookies: PASSED")

    # Create a fictional trade.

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

    _, body = request(
        opener,
        "/api/trades",
    )

    trades = json.loads(body)

    assert len(trades) == 1

    assert trades[0]["profit_loss"] == 40

    print("Trade creation and retrieval: PASSED")

    # Verify analytics.

    _, body = request(
        opener,
        "/api/analytics/summary",
    )

    assert json.loads(body)["net_profit"] == 40

    print("Performance analytics: PASSED")

    # Verify CSV export.

    headers, body = request(
        opener,
        "/api/trades/export",
    )

    assert headers["Content-Type"].startswith(
        "text/csv"
    )

    assert b"XAUUSD" in body

    print("CSV export: PASSED")

    # Verify session revocation.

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

    result = docker(
        "logs",
        CONTAINER,
        capture_output=True,
    )

    logs = result.stdout + result.stderr

    assert "auth.login.success" in logs

    assert "auth.logout_all.completed" in logs

    assert PASSWORD not in logs

    print("Authentication event logging: PASSED")

    print("\nAll Render container smoke tests passed.")


if __name__ == "__main__":

    try:

        run_smoke_tests()

    except Exception:

        docker(
            "logs",
            CONTAINER,
            check=False,
        )

        raise

    finally:

        # Remove only the randomly named test containers.

        for container in (
            CONTAINER,
            REFUSAL_CONTAINER,
        ):

            docker(
                "rm",
                "-f",
                container,
                check=False,
                capture_output=True,
            )