from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

import database
import rate_limiter


START_TIME = 10000

IP_ADDRESS = "192.0.2.10"


@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "test_rate_limiter.db",
    )

    rate_limiter.initialize_rate_limits()


def get_attempts():

    with closing(database.connect()) as conn:

        return conn.execute("""
            SELECT scope, key_hash, attempted_at
            FROM auth_attempts
            ORDER BY id
        """).fetchall()


def test_initialize_is_idempotent():

    rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=START_TIME,
    )

    rate_limiter.initialize_rate_limits()

    assert len(get_attempts()) == 1


def test_permitted_login_records_attempts():

    result = rate_limiter.check_login_attempt(
        "alice",
        IP_ADDRESS,
        now=START_TIME,
    )

    assert result is None

    rows = get_attempts()

    assert len(rows) == 2

    assert {row[0] for row in rows} == {
        "login_username",
        "login_ip",
    }


def test_login_username_limit_across_ips():

    for index in range(
        rate_limiter.LOGIN_USERNAME_LIMIT
    ):

        assert rate_limiter.check_login_attempt(
            "alice",
            f"192.0.2.{index + 1}",
            now=START_TIME,
        ) is None

    result = rate_limiter.check_login_attempt(
        "alice",
        "198.51.100.1",
        now=START_TIME,
    )

    assert result == rate_limiter.WINDOW_SECONDS

    assert rate_limiter.check_login_attempt(
        "bob",
        "198.51.100.1",
        now=START_TIME,
    ) is None


def test_login_ip_limit_across_usernames():

    for index in range(
        rate_limiter.LOGIN_IP_LIMIT
    ):

        assert rate_limiter.check_login_attempt(
            f"user{index}",
            IP_ADDRESS,
            now=START_TIME,
        ) is None

    result = rate_limiter.check_login_attempt(
        "another_user",
        IP_ADDRESS,
        now=START_TIME,
    )

    assert result == rate_limiter.WINDOW_SECONDS


def test_registration_ip_limit():

    for _ in range(
        rate_limiter.REGISTER_IP_LIMIT
    ):

        assert rate_limiter.check_registration_attempt(
            IP_ADDRESS,
            now=START_TIME,
        ) is None

    assert rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=START_TIME,
    ) == rate_limiter.WINDOW_SECONDS

    assert rate_limiter.check_registration_attempt(
        "198.51.100.2",
        now=START_TIME,
    ) is None


def test_login_and_registration_independent():

    for _ in range(
        rate_limiter.REGISTER_IP_LIMIT
    ):

        rate_limiter.check_registration_attempt(
            IP_ADDRESS,
            now=START_TIME,
        )

    assert rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=START_TIME,
    ) is not None

    assert rate_limiter.check_login_attempt(
        "alice",
        IP_ADDRESS,
        now=START_TIME,
    ) is None


def test_expiration_and_retry_after():

    for _ in range(
        rate_limiter.REGISTER_IP_LIMIT
    ):

        rate_limiter.check_registration_attempt(
            IP_ADDRESS,
            now=START_TIME,
        )

    retry_after = rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=START_TIME + 10,
    )

    assert retry_after == (
        rate_limiter.WINDOW_SECONDS - 10
    )

    assert rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=START_TIME + rate_limiter.WINDOW_SECONDS,
    ) is None

    assert len(get_attempts()) == 1


def test_sliding_window():

    for _ in range(
        rate_limiter.REGISTER_IP_LIMIT - 1
    ):

        rate_limiter.check_registration_attempt(
            IP_ADDRESS,
            now=START_TIME,
        )

    rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=START_TIME + 100,
    )

    next_time = (
        START_TIME + rate_limiter.WINDOW_SECONDS
    )

    for _ in range(
        rate_limiter.REGISTER_IP_LIMIT - 1
    ):

        assert rate_limiter.check_registration_attempt(
            IP_ADDRESS,
            now=next_time,
        ) is None

    assert rate_limiter.check_registration_attempt(
        IP_ADDRESS,
        now=next_time,
    ) == 100


def test_username_normalization():

    for _ in range(
        rate_limiter.LOGIN_USERNAME_LIMIT
    ):

        rate_limiter.check_login_attempt(
            "Alice",
            IP_ADDRESS,
            now=START_TIME,
        )

    result = rate_limiter.check_login_attempt(
        " ALICE ",
        IP_ADDRESS,
        now=START_TIME,
    )

    assert result == rate_limiter.WINDOW_SECONDS


def test_ipv4_normalization():

    assert rate_limiter.normalize_ip(
        "192.0.2.10"
    ) == "192.0.2.10"

    assert rate_limiter.normalize_ip(
        "::ffff:192.0.2.10"
    ) == "192.0.2.10"


def test_ipv6_normalization():

    assert rate_limiter.normalize_ip(
        "2001:0db8:0000:0000:0000:0000:0000:0001"
    ) == "2001:db8::1"


def test_invalid_ip_normalization():

    assert rate_limiter.normalize_ip(
        "invalid-address"
    ) == "unknown"


def test_identifiers_are_hashed():

    rate_limiter.check_login_attempt(
        "alice",
        IP_ADDRESS,
        now=START_TIME,
    )

    rows = get_attempts()

    hashes = {row[1] for row in rows}

    assert "alice" not in hashes
    assert IP_ADDRESS not in hashes

    assert rate_limiter.hash_identifier(
        "alice"
    ) in hashes

    assert rate_limiter.hash_identifier(
        IP_ADDRESS
    ) in hashes

    assert all(
        len(value) == 64
        for value in hashes
    )


def test_rejected_request_does_not_create_records():

    for _ in range(
        rate_limiter.LOGIN_USERNAME_LIMIT
    ):

        rate_limiter.check_login_attempt(
            "alice",
            IP_ADDRESS,
            now=START_TIME,
        )

    before = get_attempts()

    result = rate_limiter.check_login_attempt(
        "alice",
        "198.51.100.3",
        now=START_TIME + 10,
    )

    assert result is not None

    assert get_attempts() == before


def test_concurrent_attempts_respect_limit():

    def attempt(_):

        return rate_limiter.check_login_attempt(
            "alice",
            IP_ADDRESS,
            now=START_TIME,
        )

    with ThreadPoolExecutor(max_workers=8) as executor:

        results = list(
            executor.map(
                attempt,
                range(
                    rate_limiter.LOGIN_USERNAME_LIMIT + 10
                ),
            )
        )

    permitted = [
        result
        for result in results
        if result is None
    ]

    rejected = [
        result
        for result in results
        if result is not None
    ]

    assert len(permitted) == (
        rate_limiter.LOGIN_USERNAME_LIMIT
    )

    assert len(rejected) == 10

    assert len(get_attempts()) == (
        rate_limiter.LOGIN_USERNAME_LIMIT * 2
    )


def test_default_clock(monkeypatch):

    monkeypatch.setattr(
        rate_limiter.time,
        "time",
        lambda: START_TIME,
    )

    rate_limiter.check_registration_attempt(
        IP_ADDRESS
    )

    rows = get_attempts()

    assert rows[0][2] == START_TIME


def test_multiple_limits_use_longest_retry():

    for index in range(
        rate_limiter.LOGIN_IP_LIMIT
    ):

        rate_limiter.check_login_attempt(
            f"user{index}",
            IP_ADDRESS,
            now=START_TIME,
        )

    for _ in range(
        rate_limiter.LOGIN_USERNAME_LIMIT
    ):

        rate_limiter.check_login_attempt(
            "alice",
            "198.51.100.4",
            now=START_TIME + 100,
        )

    result = rate_limiter.check_login_attempt(
        "alice",
        IP_ADDRESS,
        now=START_TIME + 200,
    )

    assert result == (
        rate_limiter.WINDOW_SECONDS - 100
    )