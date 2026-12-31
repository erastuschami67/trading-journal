import hashlib
import ipaddress
import time

from contextlib import closing

import database
import postgres_database
import postgres_schema
import postgres_rate_limiter


# Rate limiting configuration

WINDOW_SECONDS = 15 * 60

LOGIN_USERNAME_LIMIT = 10

LOGIN_IP_LIMIT = 40

REGISTER_IP_LIMIT = 5


# Initialize the rate limiting database table

def initialize_rate_limits():

    if postgres_database.postgres_enabled():

        postgres_schema.initialize_postgres_schema()

        return

    with closing(database.connect()) as conn, conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS auth_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scope TEXT NOT NULL,
                key_hash TEXT NOT NULL,
                attempted_at INTEGER NOT NULL
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_auth_attempts_lookup
            ON auth_attempts (
                scope,
                key_hash,
                attempted_at
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_auth_attempts_expiration
            ON auth_attempts (attempted_at)
        """)


# Hash rate limiting identifiers

def hash_identifier(identifier: str) -> str:

    return hashlib.sha256(
        identifier.encode("utf-8")
    ).hexdigest()


# Normalize client IP addresses

def normalize_ip(client_ip: str) -> str:

    try:

        address = ipaddress.ip_address(client_ip)

        if isinstance(address, ipaddress.IPv6Address):

            mapped = address.ipv4_mapped

            if mapped is not None:

                return mapped.compressed

        return address.compressed

    except ValueError:

        return "unknown"


# Check and record authentication attempts

def consume_attempts(
    buckets: tuple[tuple[str, str, int], ...],
    *,
    now: int | None = None,
) -> int | None:

    # PostgreSQL rate limiting

    if postgres_database.postgres_enabled():

        return postgres_rate_limiter.consume_attempts(
            buckets,
            window_seconds=WINDOW_SECONDS,
            now=now,
        )

    # SQLite rate limiting

    with closing(database.connect()) as conn:

        # Serialize checks and updates to prevent
        # concurrent requests from bypassing limits.

        conn.execute("BEGIN IMMEDIATE")

        with conn:

            current_time = (
                int(time.time())
                if now is None
                else now
            )

            cutoff = current_time - WINDOW_SECONDS

            # Remove expired attempts.

            conn.execute("""
                DELETE FROM auth_attempts
                WHERE attempted_at <= ?
            """, (cutoff,))

            retry_after = 0

            records = []

            # Check every applicable rate limit.

            for scope, identifier, limit in buckets:

                key_hash = hash_identifier(identifier)

                row = conn.execute("""
                    SELECT attempted_at
                    FROM auth_attempts
                    WHERE scope = ?
                    AND key_hash = ?
                    ORDER BY attempted_at DESC
                    LIMIT 1 OFFSET ?
                """, (
                    scope,
                    key_hash,
                    limit - 1,
                )).fetchone()

                if row is not None:

                    available_at = (
                        row[0] + WINDOW_SECONDS
                    )

                    retry_after = max(
                        retry_after,
                        available_at - current_time,
                    )

                records.append((
                    scope,
                    key_hash,
                    current_time,
                ))

            # Reject requests when any limit is exceeded.

            if retry_after > 0:

                return retry_after

            # Record permitted attempts atomically.

            conn.executemany("""
                INSERT INTO auth_attempts (
                    scope,
                    key_hash,
                    attempted_at
                )
                VALUES (?, ?, ?)
            """, records)

            return None


# Check login rate limits

def check_login_attempt(
    username: str,
    client_ip: str,
    *,
    now: int | None = None,
) -> int | None:

    normalized_username = username.strip().lower()

    normalized_ip = normalize_ip(client_ip)

    return consume_attempts(
        (
            (
                "login_username",
                normalized_username,
                LOGIN_USERNAME_LIMIT,
            ),
            (
                "login_ip",
                normalized_ip,
                LOGIN_IP_LIMIT,
            ),
        ),
        now=now,
    )


# Check registration rate limits

def check_registration_attempt(
    client_ip: str,
    *,
    now: int | None = None,
) -> int | None:

    return consume_attempts(
        (
            (
                "register_ip",
                normalize_ip(client_ip),
                REGISTER_IP_LIMIT,
            ),
        ),
        now=now,
    )