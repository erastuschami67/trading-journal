import os
from uuid import uuid4

import pytest

from psycopg.conninfo import conninfo_to_dict
from psycopg.errors import UniqueViolation

import postgres_users

from postgres_database import connect_postgres
from postgres_schema import initialize_postgres_schema


# Configure the isolated PostgreSQL database

@pytest.fixture
def user_factory(monkeypatch):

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

    created_ids = []

    # Create isolated test users

    def create(
        username=None,
        email=None,
        password_hash="test-password-hash",
    ):

        identifier = uuid4().hex[:16]

        user = postgres_users.create_user(
            username or f"test_{identifier}",
            email or f"test_{identifier}@example.com",
            password_hash,
        )

        created_ids.append(user["id"])

        return user

    try:

        yield create

    finally:

        # Delete only users created by this fixture.

        with connect_postgres() as connection:

            for user_id in created_ids:

                connection.execute("""
                    DELETE FROM users
                    WHERE id = %s
                """, (user_id,))


# Verify public registration information

def test_create_user(user_factory):

    user = user_factory()

    assert user["id"] > 0
    assert user["username"].startswith("test_")
    assert user["email"].endswith("@example.com")
    assert user["created_at"] is not None

    assert "password_hash" not in user


# Retrieve public user information

def test_get_user_by_id(user_factory):

    created_user = user_factory()

    retrieved_user = postgres_users.get_user_by_id(
        created_user["id"]
    )

    assert retrieved_user == created_user
    assert "password_hash" not in retrieved_user


# Retrieve authentication information

def test_get_user_by_username(user_factory):

    created_user = user_factory(
        password_hash="authentication-test-hash"
    )

    retrieved_user = postgres_users.get_user_by_username(
        created_user["username"].upper()
    )

    assert retrieved_user is not None
    assert retrieved_user["id"] == created_user["id"]

    assert retrieved_user["password_hash"] == (
        "authentication-test-hash"
    )


# Prevent case-insensitive duplicate usernames

def test_duplicate_username(user_factory):

    created_user = user_factory()

    with pytest.raises(UniqueViolation):

        user_factory(
            username=created_user["username"].upper()
        )


# Prevent case-insensitive duplicate emails

def test_duplicate_email(user_factory):

    created_user = user_factory()

    with pytest.raises(UniqueViolation):

        user_factory(
            email=created_user["email"].upper()
        )


# Verify conditional password hash updates

def test_update_password_hash(user_factory):

    created_user = user_factory(
        password_hash="original-test-hash"
    )

    user_id = created_user["id"]

    assert postgres_users.update_password_hash(
        user_id,
        "incorrect-current-hash",
        "unauthorized-updated-hash",
    ) is False

    unchanged = postgres_users.get_user_by_username(
        created_user["username"]
    )

    assert unchanged["password_hash"] == (
        "original-test-hash"
    )

    assert postgres_users.update_password_hash(
        user_id,
        "original-test-hash",
        "updated-test-hash",
    ) is True

    updated = postgres_users.get_user_by_username(
        created_user["username"]
    )

    assert updated["password_hash"] == (
        "updated-test-hash"
    )


# Handle nonexistent accounts

def test_missing_user(user_factory):

    assert postgres_users.get_user_by_id(-1) is None

    assert postgres_users.get_user_by_username(
        f"missing_{uuid4().hex}"
    ) is None

    assert postgres_users.update_password_hash(
        -1,
        "original-hash",
        "updated-hash",
    ) is False