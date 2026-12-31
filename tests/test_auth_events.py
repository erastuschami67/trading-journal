import json
import logging

import pytest

from fastapi.testclient import TestClient

import database
import sessions
import rate_limiter

from api import create_app

from auth_events import log_auth_event

from request_limits import MAX_AUTH_REQUEST_BYTES


LOGGER_NAME = "uvicorn.error.auth"

TEST_PASSWORD = "TemporaryDemoPassword123!"

HEADERS = {
    "Origin": "https://testserver",
    "X-CSRF-Protection": "1",
}


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "auth_events_test.db"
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


def read_events(caplog):

    return [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == LOGGER_NAME
    ]


# Ignore unrelated and unsupported events.

def test_unapproved_events_are_ignored(caplog):

    caplog.set_level(
        logging.INFO,
        logger=LOGGER_NAME
    )

    log_auth_event("GET", "/auth/login", 200)

    log_auth_event("POST", "/trades", 201)

    log_auth_event("POST", "/auth/login", 999)

    assert read_events(caplog) == []


# Verify event structure and severity.

def test_authentication_event_structure(caplog):

    caplog.set_level(
        logging.INFO,
        logger=LOGGER_NAME
    )

    log_auth_event("POST", "/auth/login", 200)

    log_auth_event("POST", "/auth/login", 401)

    events = read_events(caplog)

    assert len(events) == 2

    assert events[0]["event"] == "auth.login.success"

    assert events[0]["outcome"] == "success"

    assert events[1]["event"] == "auth.login.failure"

    assert events[1]["outcome"] == "rejected"

    assert events[1]["status_code"] == 401

    assert events[0]["timestamp"].endswith("+00:00")

    assert caplog.records[0].levelno == logging.INFO

    assert caplog.records[1].levelno == logging.WARNING


# Verify authentication lifecycle logging and privacy.

def test_authentication_lifecycle_logging(
    client,
    caplog
):

    caplog.set_level(
        logging.INFO,
        logger=LOGGER_NAME
    )

    registration = {
        "username": "alice",
        "email": "alice@example.com",
        "password": TEST_PASSWORD,
    }

    assert client.post(
        "/auth/register",
        json=registration
    ).status_code == 201

    assert client.post(
        "/auth/register",
        json=registration
    ).status_code == 409

    assert client.post(
        "/auth/login",
        json={
            "username": "alice",
            "password": "IncorrectPassword123!",
        }
    ).status_code == 401

    login_data = {
        "username": "alice",
        "password": TEST_PASSWORD,
    }

    assert client.post(
        "/auth/login",
        json=login_data
    ).status_code == 200

    first_token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    assert client.post(
        "/auth/logout"
    ).status_code == 204

    assert client.post(
        "/auth/login",
        json=login_data
    ).status_code == 200

    second_token = client.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    assert client.post(
        "/auth/logout-all"
    ).status_code == 204

    events = read_events(caplog)

    names = [
        event["event"]
        for event in events
    ]

    assert names == [
        "auth.register.success",
        "auth.register.conflict",
        "auth.login.failure",
        "auth.login.success",
        "auth.logout.completed",
        "auth.login.success",
        "auth.logout_all.completed",
    ]

    log_text = json.dumps(events)

    assert TEST_PASSWORD not in log_text

    assert "IncorrectPassword123!" not in log_text

    assert "alice@example.com" not in log_text

    assert "alice" not in log_text

    assert first_token not in log_text

    assert second_token not in log_text


# Verify rate-limit events.

def test_rate_limit_event(
    client,
    caplog,
    monkeypatch
):

    caplog.set_level(
        logging.INFO,
        logger=LOGGER_NAME
    )

    monkeypatch.setattr(
        rate_limiter,
        "check_login_attempt",
        lambda *args, **kwargs: 60
    )

    response = client.post(
        "/auth/login",
        json={
            "username": "alice",
            "password": TEST_PASSWORD,
        }
    )

    assert response.status_code == 429

    events = read_events(caplog)

    assert events[-1]["event"] == (
        "auth.login.rate_limited"
    )


# Verify rejected request events.

@pytest.mark.parametrize(
    "content,content_type,status,event_name",
    [
        (
            b"A" * (MAX_AUTH_REQUEST_BYTES + 1),
            "application/json",
            413,
            "auth.login.body_too_large",
        ),
        (
            b"username=alice",
            "text/plain",
            415,
            "auth.login.unsupported_media_type",
        ),
        (
            b"{}",
            "application/json",
            422,
            "auth.login.validation_failed",
        ),
    ],
)
def test_rejected_request_events(
    client,
    caplog,
    content,
    content_type,
    status,
    event_name
):

    caplog.set_level(
        logging.INFO,
        logger=LOGGER_NAME
    )

    response = client.post(
        "/auth/login",
        content=content,
        headers={
            "Content-Type": content_type,
        },
    )

    assert response.status_code == status

    events = read_events(caplog)

    assert events[-1]["event"] == event_name

    assert events[-1]["status_code"] == status