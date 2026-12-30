import sqlite3
import secrets
import pytest

from contextlib import closing

import database
import sessions


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "sessions_test.db"
    )

    database.initialize_database()

    sessions.initialize_sessions()


def create_test_user(username):

    with closing(database.connect()) as conn, conn:

        cursor = conn.execute("""
            INSERT INTO users (
                username,
                email,
                password_hash
            )
            VALUES (?, ?, ?)
        """, (
            username,
            f"{username}@example.com",
            "test-placeholder-hash"
        ))

        return cursor.lastrowid


@pytest.fixture
def user_id():

    return create_test_user("alice")


def test_create_session(user_id):

    token = sessions.create_session(user_id)

    assert isinstance(token, str)

    assert len(token) == 43

    assert sessions.valid_token_format(token)


def test_token_stored_as_hash(user_id):

    token = sessions.create_session(user_id)

    with closing(database.connect()) as conn:

        stored_hash = conn.execute("""
            SELECT token_hash
            FROM sessions
            WHERE user_id = ?
        """, (
            user_id,
        )).fetchone()[0]

    assert stored_hash != token

    assert stored_hash == sessions.hash_token(token)

    assert len(stored_hash) == 64


def test_unique_session_tokens(user_id):

    first_token = sessions.create_session(user_id)

    second_token = sessions.create_session(user_id)

    assert first_token != second_token


def test_get_authenticated_user(user_id):

    token = sessions.create_session(user_id)

    user = sessions.get_session_user(token)

    assert user is not None

    assert user["id"] == user_id

    assert user["username"] == "alice"

    assert "password_hash" not in user


def test_unknown_session():

    token = secrets.token_urlsafe(32)

    assert sessions.get_session_user(token) is None


def test_invalid_session_tokens():

    invalid_tokens = [
        None,
        "",
        "invalid-token",
        "@" * 43,
        "a" * 44,
    ]

    for token in invalid_tokens:

        assert sessions.get_session_user(
            token
        ) is None


def test_expired_session(user_id):

    token = sessions.create_session(user_id)

    with closing(database.connect()) as conn, conn:

        conn.execute("""
            UPDATE sessions
            SET expires_at = 0
            WHERE token_hash = ?
        """, (
            sessions.hash_token(token),
        ))

    assert sessions.get_session_user(token) is None


def test_logout(user_id):

    token = sessions.create_session(user_id)

    assert sessions.get_session_user(
        token
    ) is not None

    assert sessions.delete_session(token) is True

    assert sessions.get_session_user(token) is None

    assert sessions.delete_session(token) is False


def test_revoke_all_user_sessions(user_id):

    other_user = create_test_user("bob")

    first_token = sessions.create_session(user_id)

    second_token = sessions.create_session(user_id)

    other_token = sessions.create_session(other_user)

    revoked = sessions.revoke_user_sessions(
        user_id
    )

    assert revoked == 2

    assert sessions.get_session_user(
        first_token
    ) is None

    assert sessions.get_session_user(
        second_token
    ) is None

    assert sessions.get_session_user(
        other_token
    ) is not None


def test_purge_expired_sessions(user_id):

    expired_token = sessions.create_session(user_id)

    active_token = sessions.create_session(user_id)

    with closing(database.connect()) as conn, conn:

        conn.execute("""
            UPDATE sessions
            SET expires_at = 0
            WHERE token_hash = ?
        """, (
            sessions.hash_token(expired_token),
        ))

    removed = sessions.purge_expired_sessions()

    assert removed == 1

    assert sessions.get_session_user(
        expired_token
    ) is None

    assert sessions.get_session_user(
        active_token
    ) is not None


def test_session_requires_valid_user():

    with pytest.raises(sqlite3.IntegrityError):

        sessions.create_session(99999)


def test_sessions_deleted_with_user(user_id):

    token = sessions.create_session(user_id)

    with closing(database.connect()) as conn, conn:

        conn.execute("""
            DELETE FROM users
            WHERE id = ?
        """, (
            user_id,
        ))

        remaining_sessions = conn.execute("""
            SELECT COUNT(*)
            FROM sessions
            WHERE user_id = ?
        """, (
            user_id,
        )).fetchone()[0]

    assert remaining_sessions == 0

    assert sessions.get_session_user(token) is None