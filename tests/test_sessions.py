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


# Session security hardening tests

@pytest.fixture
def session_clock(monkeypatch):

    from types import SimpleNamespace

    clock = [1_800_000_000]

    monkeypatch.setattr(
        sessions,
        "time",
        SimpleNamespace(time=lambda: clock[0])
    )

    return clock


def test_session_activity_refreshes_idle_timeout(
    user_id, session_clock
):

    token = sessions.create_session(user_id)

    initial_time = session_clock[0]

    session_clock[0] += 20 * 60

    assert sessions.get_session_user(token) is not None

    session_clock[0] += 20 * 60

    assert sessions.get_session_user(token) is not None

    with closing(database.connect()) as conn:

        last_seen, expires_at = conn.execute("""
            SELECT last_seen_at, expires_at
            FROM sessions
            WHERE token_hash = ?
        """, (
            sessions.hash_token(token),
        )).fetchone()

    assert last_seen == session_clock[0]

    assert expires_at == (
        initial_time + sessions.SESSION_DURATION
    )


def test_session_expires_at_idle_boundary(
    user_id, session_clock
):

    token = sessions.create_session(user_id)

    session_clock[0] += sessions.SESSION_IDLE_TIMEOUT

    assert sessions.get_session_user(token) is None

    with closing(database.connect()) as conn:

        remaining = conn.execute("""
            SELECT COUNT(*)
            FROM sessions
            WHERE token_hash = ?
        """, (
            sessions.hash_token(token),
        )).fetchone()[0]

    assert remaining == 0


def test_absolute_expiration_despite_activity(
    user_id, session_clock
):

    token = sessions.create_session(user_id)

    start_time = session_clock[0]

    for elapsed in range(
        15 * 60,
        sessions.SESSION_DURATION,
        15 * 60
    ):

        session_clock[0] = start_time + elapsed

        assert sessions.get_session_user(token) is not None

    session_clock[0] = (
        start_time + sessions.SESSION_DURATION
    )

    assert sessions.get_session_user(token) is None


def test_purge_inactive_sessions(
    user_id, session_clock
):

    inactive_token = sessions.create_session(user_id)

    session_clock[0] += 20 * 60

    active_token = sessions.create_session(user_id)

    session_clock[0] += 10 * 60

    assert sessions.purge_expired_sessions() == 1

    assert sessions.get_session_user(
        inactive_token
    ) is None

    assert sessions.get_session_user(
        active_token
    ) is not None


def test_new_session_removes_inactive_sessions(
    user_id, session_clock
):

    old_token = sessions.create_session(user_id)

    session_clock[0] += sessions.SESSION_IDLE_TIMEOUT

    new_token = sessions.create_session(user_id)

    with closing(database.connect()) as conn:

        stored_tokens = conn.execute("""
            SELECT token_hash
            FROM sessions
            WHERE user_id = ?
        """, (user_id,)).fetchall()

    assert stored_tokens == [
        (sessions.hash_token(new_token),)
    ]

    assert sessions.get_session_user(old_token) is None

    assert sessions.get_session_user(new_token) is not None


def test_legacy_session_migration(
    user_id, session_clock
):

    token = secrets.token_urlsafe(32)

    created_at = session_clock[0] - 10 * 60

    expires_at = created_at + sessions.SESSION_DURATION

    # Recreate the previous sessions schema
    # using the isolated test database.

    with closing(database.connect()) as conn, conn:

        conn.execute("DROP TABLE sessions")

        conn.execute("""
            CREATE TABLE sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        conn.execute("""
            INSERT INTO sessions (
                user_id,
                token_hash,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            sessions.hash_token(token),
            created_at,
            expires_at
        ))

    sessions.initialize_sessions()

    with closing(database.connect()) as conn:

        last_seen = conn.execute("""
            SELECT last_seen_at
            FROM sessions
            WHERE token_hash = ?
        """, (
            sessions.hash_token(token),
        )).fetchone()[0]

    assert last_seen == created_at

    assert sessions.get_session_user(token) is not None

    # Repeated initialization must preserve activity.

    sessions.initialize_sessions()

    with closing(database.connect()) as conn:

        last_seen = conn.execute("""
            SELECT last_seen_at
            FROM sessions
            WHERE token_hash = ?
        """, (
            sessions.hash_token(token),
        )).fetchone()[0]

    assert last_seen == session_clock[0]