import hashlib
import os
import time

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from psycopg.conninfo import conninfo_to_dict

import postgres_rate_limiter

from postgres_database import connect_postgres
from postgres_schema import initialize_postgres_schema


WINDOW_SECONDS = 15 * 60


# Configure an isolated rate limiting environment

@pytest.fixture
def rate_scope(monkeypatch):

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

    scope = f"test{uuid4().hex}"

    try:

        yield scope

    finally:

        # Delete only this test's rate-limit records.

        with connect_postgres() as connection:

            connection.execute("""
                DELETE FROM auth_attempts
                WHERE scope LIKE %s
            """, (scope + "%",))


# Retrieve the number of stored attempts

def count_attempts(scope):

    with connect_postgres() as connection:

        return connection.execute("""
            SELECT COUNT(*)
            FROM auth_attempts
            WHERE scope = %s
        """, (scope,)).fetchone()[0]


# Permit attempts until the limit is reached

def test_rate_limit_enforcement(rate_scope):

    now = int(time.time())

    buckets = (
        (rate_scope, "example-user", 3),
    )

    for _ in range(3):

        assert postgres_rate_limiter.consume_attempts(
            buckets,
            now=now
        ) is None

    assert postgres_rate_limiter.consume_attempts(
        buckets,
        now=now
    ) == WINDOW_SECONDS


# Keep different identifiers independent

def test_identifier_isolation(rate_scope):

    now = int(time.time())

    first = (
        (rate_scope, "first-user", 1),
    )

    second = (
        (rate_scope, "second-user", 1),
    )

    assert postgres_rate_limiter.consume_attempts(
        first,
        now=now
    ) is None

    assert postgres_rate_limiter.consume_attempts(
        first,
        now=now
    ) == WINDOW_SECONDS

    assert postgres_rate_limiter.consume_attempts(
        second,
        now=now
    ) is None


# Keep different rate limiting scopes independent

def test_scope_isolation(rate_scope):

    now = int(time.time())

    login = (
        (rate_scope + "_login", "identifier", 1),
    )

    register = (
        (rate_scope + "_register", "identifier", 1),
    )

    assert postgres_rate_limiter.consume_attempts(
        login,
        now=now
    ) is None

    assert postgres_rate_limiter.consume_attempts(
        login,
        now=now
    ) == WINDOW_SECONDS

    assert postgres_rate_limiter.consume_attempts(
        register,
        now=now
    ) is None


# Enforce the rolling-window expiration boundary

def test_window_expiration(rate_scope):

    now = int(time.time())

    buckets = (
        (rate_scope, "example-user", 1),
    )

    assert postgres_rate_limiter.consume_attempts(
        buckets,
        now=now
    ) is None

    assert postgres_rate_limiter.consume_attempts(
        buckets,
        now=now + WINDOW_SECONDS - 1
    ) == 1

    assert postgres_rate_limiter.consume_attempts(
        buckets,
        now=now + WINDOW_SECONDS
    ) is None


# Store hashed identifiers instead of raw values

def test_identifier_hash_storage(rate_scope):

    now = int(time.time())

    identifier = "private-test-identifier"

    postgres_rate_limiter.consume_attempts(
        ((rate_scope, identifier, 5),),
        now=now
    )

    with connect_postgres() as connection:

        key_hash = connection.execute("""
            SELECT key_hash
            FROM auth_attempts
            WHERE scope = %s
        """, (rate_scope,)).fetchone()[0]

    expected_hash = hashlib.sha256(
        identifier.encode("utf-8")
    ).hexdigest()

    assert key_hash == expected_hash

    assert key_hash != identifier


# Rejected attempts must not create additional records

def test_rejected_attempt_not_recorded(rate_scope):

    now = int(time.time())

    buckets = (
        (rate_scope, "example-user", 1),
    )

    postgres_rate_limiter.consume_attempts(
        buckets,
        now=now
    )

    for _ in range(5):

        assert postgres_rate_limiter.consume_attempts(
            buckets,
            now=now
        ) == WINDOW_SECONDS

    assert count_attempts(rate_scope) == 1


# Reject multiple buckets atomically

def test_multiple_bucket_atomicity(rate_scope):

    now = int(time.time())

    blocked_scope = rate_scope + "_blocked"
    available_scope = rate_scope + "_available"

    blocked = (
        (blocked_scope, "example-user", 1),
    )

    assert postgres_rate_limiter.consume_attempts(
        blocked,
        now=now
    ) is None

    combined = (
        (available_scope, "example-ip", 1),
        (blocked_scope, "example-user", 1),
    )

    assert postgres_rate_limiter.consume_attempts(
        combined,
        now=now
    ) == WINDOW_SECONDS

    assert count_attempts(available_scope) == 0

    assert count_attempts(blocked_scope) == 1


# Return the longest applicable retry delay

def test_maximum_retry_after(rate_scope):

    now = int(time.time())

    first = (
        (rate_scope + "_first", "example-user", 1),
    )

    second = (
        (rate_scope + "_second", "example-ip", 1),
    )

    postgres_rate_limiter.consume_attempts(
        first,
        now=now
    )

    postgres_rate_limiter.consume_attempts(
        second,
        now=now + 30
    )

    retry_after = postgres_rate_limiter.consume_attempts(
        first + second,
        now=now + 60
    )

    assert retry_after == WINDOW_SECONDS - 30


# Prevent concurrent rate limiting bypasses

def test_concurrent_rate_limiting(rate_scope):

    now = int(time.time())

    buckets = (
        (rate_scope, "concurrent-user", 3),
    )

    def attempt():

        return postgres_rate_limiter.consume_attempts(
            buckets,
            now=now
        )

    with ThreadPoolExecutor(
        max_workers=8
    ) as executor:

        results = list(
            executor.map(
                lambda _: attempt(),
                range(8)
            )
        )

    permitted = sum(
        result is None
        for result in results
    )

    rejected = sum(
        result == WINDOW_SECONDS
        for result in results
    )

    assert permitted == 3

    assert rejected == 5

    assert count_attempts(rate_scope) == 3


# Remove expired rate limiting records

def test_expired_attempt_cleanup(rate_scope):

    now = int(time.time())

    old = (
        (rate_scope + "_old", "old-user", 5),
    )

    active = (
        (rate_scope + "_active", "active-user", 5),
    )

    postgres_rate_limiter.consume_attempts(
        old,
        now=now
    )

    postgres_rate_limiter.consume_attempts(
        active,
        now=now + WINDOW_SECONDS
    )

    assert count_attempts(
        rate_scope + "_old"
    ) == 0

    assert count_attempts(
        rate_scope + "_active"
    ) == 1