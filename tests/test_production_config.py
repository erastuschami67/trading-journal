import pytest

from fastapi.testclient import TestClient

import database

from api import create_app

from production_config import (
    ConfigurationError,
    validate_runtime_configuration,
)


PRODUCTION_ORIGIN = "https://journal.example.com"

TEST_PASSWORD = "TemporaryDemoPassword123!"


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "production_config_test.db"
    )


@pytest.fixture
def production_environment(monkeypatch):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "production"
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0"
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        PRODUCTION_ORIGIN
    )


# Development remains the default environment.

def test_default_development_environment(monkeypatch):

    monkeypatch.delenv(
        "TRADING_JOURNAL_ENV",
        raising=False
    )

    assert validate_runtime_configuration() is False


# Reject unknown environments.

def test_invalid_environment(monkeypatch):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "unknown"
    )

    with pytest.raises(ConfigurationError):

        create_app()


# Production cannot enable insecure local development.

def test_production_rejects_local_dev(
    production_environment,
    monkeypatch
):

    monkeypatch.setenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "1"
    )

    with pytest.raises(ConfigurationError):

        create_app()


# Reject invalid production origins.

@pytest.mark.parametrize(
    "origin",
    [
        "",
        "http://journal.example.com",
        "https://journal.example.com/path",
        "https://journal.example.com?query=1",
        "https://journal.example.com#fragment",
        "https://user:password@journal.example.com",
        "https://journal.example.com:65536",
        "https://journal.example.com:0",
        "https://localhost",
        "https://JOURNAL.example.com",
        "https://journal.example.com:443",
        " https://journal.example.com",
        "https://*.example.com",
        "https://journal.example.com:abc",
        "https://[::1]",
    ],
)
def test_invalid_production_origins(
    production_environment,
    monkeypatch,
    origin
):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        origin
    )

    with pytest.raises(ConfigurationError):

        create_app()


# Accept valid HTTPS origins.

@pytest.mark.parametrize(
    "origin",
    [
        "https://journal.example.com",
        "https://journal.example.com/",
        "https://journal.example.com:8443",
    ],
)
def test_valid_production_origins(
    production_environment,
    monkeypatch,
    origin
):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        origin
    )

    assert validate_runtime_configuration() is True


# API documentation remains available in development.

def test_development_documentation(
    isolated_database,
    monkeypatch
):

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "development"
    )

    with TestClient(create_app()) as client:

        assert client.get("/docs").status_code == 200

        assert client.get("/redoc").status_code == 200

        assert client.get("/openapi.json").status_code == 200


# Verify production application behaviour.

def test_production_application(
    isolated_database,
    production_environment,
):

    with TestClient(
        create_app(),
        base_url=PRODUCTION_ORIGIN,
        headers={
            "Origin": PRODUCTION_ORIGIN,
            "X-CSRF-Protection": "1",
        }
    ) as client:

        # Public API health check remains available.

        assert client.get("/health").status_code == 200

        # Public API documentation is disabled.

        assert client.get("/docs").status_code == 404

        assert client.get("/redoc").status_code == 404

        assert client.get("/openapi.json").status_code == 404

        # Registration and login remain available.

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

        # Production cookies must remain secure.

        cookie = response.headers["set-cookie"].lower()

        assert "; secure" in cookie

        assert "httponly" in cookie

        assert "samesite=strict" in cookie

        # Trusted origin is permitted.

        assert response.headers[
            "access-control-allow-origin"
        ] == PRODUCTION_ORIGIN

        # Local development origins must be rejected.

        response = client.options(
            "/trades",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers":
                    "X-CSRF-Protection",
            },
        )

        assert response.status_code == 400

        assert (
            "access-control-allow-origin"
            not in response.headers
        )