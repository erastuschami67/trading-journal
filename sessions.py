import hashlib
import re
import secrets
import time

import sqlite3

from contextlib import closing

import database


# Session configuration

SESSION_DURATION = 8 * 60 * 60

SESSION_COOKIE_NAME = "trading_journal_session"


# Create the sessions table

def initialize_sessions():

    with closing(database.connect()) as conn, conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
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
            CREATE INDEX IF NOT EXISTS
            idx_sessions_user_id
            ON sessions(user_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_expires_at
            ON sessions(expires_at)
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

    created_at = int(time.time())

    expires_at = created_at + SESSION_DURATION

    with closing(database.connect()) as conn, conn:

        # Remove expired sessions

        conn.execute("""
            DELETE FROM sessions
            WHERE expires_at <= ?
        """, (
            created_at,
        ))

        # Store the token hash, never the raw token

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
            token_hash,
            created_at,
            expires_at
        ))

    return token


# Retrieve the authenticated user

def get_session_user(token):

    if not valid_token_format(token):

        return None

    token_hash = hash_token(token)

    current_time = int(time.time())

    with closing(database.connect()) as conn:

        conn.row_factory = sqlite3.Row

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
        """, (
            token_hash,
            current_time
        )).fetchone()

        if user is None:

            return None

        return dict(user)


# Revoke a single session during logout

def delete_session(token) -> bool:

    if not valid_token_format(token):

        return False

    token_hash = hash_token(token)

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

    with closing(database.connect()) as conn, conn:

        cursor = conn.execute("""
            DELETE FROM sessions
            WHERE user_id = ?
        """, (
            user_id,
        ))

        return cursor.rowcount


# Remove expired sessions

def purge_expired_sessions() -> int:

    current_time = int(time.time())

    with closing(database.connect()) as conn, conn:

        cursor = conn.execute("""
            DELETE FROM sessions
            WHERE expires_at <= ?
        """, (
            current_time,
        ))

        return cursor.rowcount