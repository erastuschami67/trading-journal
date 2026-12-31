import hashlib
import os
import time

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from psycopg.conninfo import conninfo_to_dict

import postgres_sessions
import postgres_users

from postgres_database import connect_postgres
from postgres_schema import initialize_postgres_schema


SESSION_DURATION = 8 * 60 * 60

IDLE_TIMEOUT = 30 * 60


# Configure isolated PostgreSQL test users

@pytest.fixture
def session_users(monkeypatch):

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
            "Tests require a dedicated local "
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

    with connect_postgres() as connection:

        actual_database = connection.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        assert actual_database == "journal_test"

    initialize_postgres_schema()

    identifier = uuid4().hex[:16]

    first_user = postgres_users.create_user(
        f"session_a_{identifier}",
        f"session_a_{identifier}@example.com",
        "test-password-hash",
    )

    second_user = postgres_users.create_user(
        f"session_b_{identifier}",
        f"session_b_{identifier}@example.com",
        "test-password-hash",
    )

    try:

        yield first_user["id"], second_user["id"]

    finally:

        with connect_postgres() as connection:

            connection.execute("""
                DELETE FROM users
                WHERE id IN (%s, %s)
            """, (
                first_user["id"],
                second_user["id"],
            ))


# Generate and store a hashed test session

def make_session(
    user_id,
    created_at,
    lifetime=SESSION_DURATION,
):

    token_hash = hashlib.sha256(
        uuid4().hex.encode("ascii")
    ).hexdigest()

    postgres_sessions.create_session(
        user_id=user_id,
        token_hash=token_hash,
        created_at=created_at,
        expires_at=created_at + lifetime,
        idle_cutoff=created_at - IDLE_TIMEOUT,
    )

    return token_hash


# Retrieve the stored session record

def read_session(token_hash):

    with connect_postgres() as connection:

        return connection.execute("""
            SELECT
                created_at,
                expires_at,
                last_seen_at
            FROM sessions
            WHERE token_hash = %s
        """, (token_hash,)).fetchone()


# Validate a session at a specific time

def validate_session(token_hash, current_time):

    return postgres_sessions.get_session_user(
        token_hash,
        current_time,
        current_time - IDLE_TIMEOUT,
    )


# Create and validate an authenticated session

def test_create_and_validate_session(session_users):

    user_id, _ = session_users

    now = int(time.time())

    token_hash = make_session(user_id, now)

    user = validate_session(token_hash, now)

    assert user is not None

    assert user["id"] == user_id

    assert "password_hash" not in user
    assert "token_hash" not in user

    assert read_session(token_hash) == (
        now,
        now + SESSION_DURATION,
        now,
    )


# Reject an unknown session

def test_unknown_session(session_users):

    now = int(time.time())

    assert validate_session(
        uuid4().hex,
        now
    ) is None


# Enforce absolute expiration

def test_absolute_session_expiration(session_users):

    user_id, _ = session_users

    now = int(time.time())

    token_hash = make_session(
        user_id,
        now,
        lifetime=120,
    )

    assert validate_session(
        token_hash,
        now + 119
    ) is not None

    assert validate_session(
        token_hash,
        now + 120
    ) is None

    assert read_session(token_hash) is None


# Enforce the inactivity timeout

def test_idle_session_expiration(session_users):

    user_id, _ = session_users

    now = int(time.time())

    token_hash = make_session(user_id, now)

    assert validate_session(
        token_hash,
        now + IDLE_TIMEOUT
    ) is None

    assert read_session(token_hash) is None


# Verify that concurrent updates never move
# session activity backwards.

def test_concurrent_activity_updates(session_users):

    user_id, _ = session_users

    now = int(time.time())

    token_hash = make_session(user_id, now)

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        first = executor.submit(
            validate_session,
            token_hash,
            now + 100,
        )

        second = executor.submit(
            validate_session,
            token_hash,
            now + 50,
        )

        assert first.result() is not None
        assert second.result() is not None

    created_at, expires_at, last_seen_at = (
        read_session(token_hash)
    )

    assert created_at == now

    assert expires_at == (
        now + SESSION_DURATION
    )

    assert last_seen_at == now + 100


# Revoke a single session

def test_single_session_logout(session_users):

    user_id, _ = session_users

    now = int(time.time())

    first = make_session(user_id, now)
    second = make_session(user_id, now)

    assert postgres_sessions.delete_session(
        first
    ) is True

    assert validate_session(first, now) is None

    assert validate_session(second, now) is not None

    assert postgres_sessions.delete_session(
        first
    ) is False


# Revoke all sessions without affecting another account

def test_revoke_user_sessions(session_users):

    first_user, second_user = session_users

    now = int(time.time())

    first = make_session(first_user, now)
    second = make_session(first_user, now)
    other = make_session(second_user, now)

    assert postgres_sessions.revoke_user_sessions(
        first_user
    ) == 2

    assert validate_session(first, now) is None
    assert validate_session(second, now) is None

    other_session = validate_session(other, now)

    assert other_session is not None
    assert other_session["id"] == second_user


# Purge expired and inactive sessions

def test_purge_expired_sessions(session_users):

    user_id, _ = session_users

    now = int(time.time())

    expired = make_session(
        user_id,
        now,
        lifetime=120,
    )

    inactive = make_session(user_id, now)

    active = make_session(user_id, now)

    assert validate_session(
        active,
        now + 1000
    ) is not None

    removed = postgres_sessions.purge_expired_sessions(
        now + IDLE_TIMEOUT,
        now,
    )

    assert removed >= 2

    assert read_session(expired) is None
    assert read_session(inactive) is None
    assert read_session(active) is not None


# Delete sessions automatically when a user is deleted

def test_session_cascade_delete(session_users):

    user_id, _ = session_users

    now = int(time.time())

    token_hash = make_session(user_id, now)

    with connect_postgres() as connection:

        connection.execute("""
            DELETE FROM users
            WHERE id = %s
        """, (user_id,))

    assert read_session(token_hash) is None

    assert validate_session(token_hash, now) is None


# Remove expired sessions during session creation

def test_creation_purges_expired_sessions(session_users):

    user_id, _ = session_users

    now = int(time.time())

    expired = make_session(
        user_id,
        now,
        lifetime=120,
    )

    active = make_session(
        user_id,
        now + 120,
    )

    assert read_session(expired) is None

    assert validate_session(
        active,
        now + 120
    ) is not None