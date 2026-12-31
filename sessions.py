import hashlib
import re
import secrets
import sqlite3
import time

from contextlib import closing

import database
import postgres_database
import postgres_schema
import postgres_sessions


# Session configuration

SESSION_DURATION = 8 * 60 * 60

SESSION_IDLE_TIMEOUT = 30 * 60

SESSION_COOKIE_NAME = "trading_journal_session"


# Create and migrate the sessions table

def initialize_sessions():

    if postgres_database.postgres_enabled():

        postgres_schema.initialize_postgres_schema()

        return

    with closing(database.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                last_seen_at INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        columns = {
            column[1]
            for column in conn.execute(
                "PRAGMA table_info(sessions)"
            ).fetchall()
        }

        # Upgrade databases created before idle expiration

        if "last_seen_at" not in columns:

            conn.execute("""
                ALTER TABLE sessions
                ADD COLUMN last_seen_at
                INTEGER NOT NULL DEFAULT 0
            """)

            conn.execute("""
                UPDATE sessions
                SET last_seen_at = created_at
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_user_id
            ON sessions(user_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_expires_at
            ON sessions(expires_at)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_last_seen_at
            ON sessions(last_seen_at)
        """)


# Validate the session token format

def valid_token_format(token):

    if not isinstance(token, str):

        return False

    return re.fullmatch(
        r"[A-Za-z0-9_-]{43}",
        token
    ) is not None


# Hash the session token

def hash_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("ascii")
    ).hexdigest()


# Create an authenticated session

def create_session(user_id: int) -> str:

    token = secrets.token_urlsafe(32)

    token_hash = hash_token(token)

    # PostgreSQL session storage

    if postgres_database.postgres_enabled():

        created_at = int(time.time())

        postgres_sessions.create_session(
            user_id=user_id,
            token_hash=token_hash,
            created_at=created_at,
            expires_at=created_at + SESSION_DURATION,
            idle_cutoff=created_at - SESSION_IDLE_TIMEOUT,
        )

        return token

    # SQLite session storage

    with closing(database.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        created_at = int(time.time())

        expires_at = created_at + SESSION_DURATION

        idle_cutoff = created_at - SESSION_IDLE_TIMEOUT

        # Remove expired and inactive sessions

        conn.execute("""
            DELETE FROM sessions
            WHERE expires_at <= ?
            OR last_seen_at <= ?
        """, (
            created_at,
            idle_cutoff
        ))

        conn.execute("""
            INSERT INTO sessions (
                user_id,
                token_hash,
                created_at,
                expires_at,
                last_seen_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            token_hash,
            created_at,
            expires_at,
            created_at
        ))

    return token


# Retrieve the authenticated user and update activity

def get_session_user(token):

    if not valid_token_format(token):

        return None

    token_hash = hash_token(token)

    # PostgreSQL session retrieval

    if postgres_database.postgres_enabled():

        current_time = int(time.time())

        return postgres_sessions.get_session_user(
            token_hash=token_hash,
            current_time=current_time,
            idle_cutoff=current_time - SESSION_IDLE_TIMEOUT,
        )

    # SQLite session retrieval

    with closing(database.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        conn.row_factory = sqlite3.Row

        current_time = int(time.time())

        idle_cutoff = current_time - SESSION_IDLE_TIMEOUT

        # Remove the session if either timeout has expired

        conn.execute("""
            DELETE FROM sessions
            WHERE token_hash = ?
            AND (
                expires_at <= ?
                OR last_seen_at <= ?
            )
        """, (
            token_hash,
            current_time,
            idle_cutoff
        ))

        user = conn.execute("""
            SELECT
                users.id,
                users.username,
                users.email,
                users.created_at
            FROM sessions
            JOIN users
                ON users.id = sessions.user_id
            WHERE sessions.token_hash = ?
            AND sessions.expires_at > ?
            AND sessions.last_seen_at > ?
        """, (
            token_hash,
            current_time,
            idle_cutoff
        )).fetchone()

        if user is None:

            return None

        # Refresh inactivity timeout without extending
        # the maximum session lifetime

        conn.execute("""
            UPDATE sessions
            SET last_seen_at = MAX(last_seen_at, ?)
            WHERE token_hash = ?
        """, (
            current_time,
            token_hash,
        ))

        return dict(user)


# Revoke a single session during logout

def delete_session(token) -> bool:

    if not valid_token_format(token):

        return False

    token_hash = hash_token(token)

    if postgres_database.postgres_enabled():

        return postgres_sessions.delete_session(
            token_hash
        )

    with closing(database.connect()) as conn, conn:

        cursor = conn.execute("""
            DELETE FROM sessions
            WHERE token_hash = ?
        """, (
            token_hash,
        ))

        return cursor.rowcount > 0


# Revoke all sessions belonging to a user

def revoke_user_sessions(user_id: int) -> int:

    if postgres_database.postgres_enabled():

        return postgres_sessions.revoke_user_sessions(
            user_id
        )

    with closing(database.connect()) as conn, conn:

        cursor = conn.execute("""
            DELETE FROM sessions
            WHERE user_id = ?
        """, (
            user_id,
        ))

        return cursor.rowcount


# Remove expired and inactive sessions

def purge_expired_sessions() -> int:

    if postgres_database.postgres_enabled():

        current_time = int(time.time())

        return postgres_sessions.purge_expired_sessions(
            current_time=current_time,
            idle_cutoff=current_time - SESSION_IDLE_TIMEOUT,
        )

    with closing(database.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        current_time = int(time.time())

        idle_cutoff = current_time - SESSION_IDLE_TIMEOUT

        cursor = conn.execute("""
            DELETE FROM sessions
            WHERE expires_at <= ?
            OR last_seen_at <= ?
        """, (
            current_time,
            idle_cutoff
        ))

        return cursor.rowcount