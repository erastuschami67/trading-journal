import hashlib
import time

from postgres_database import connect_postgres


# Serialize rate limiting operations across
# concurrent application processes.

RATE_LIMIT_LOCK_ID = 2026123103


# Hash rate limiting identifiers

def hash_identifier(identifier):

    return hashlib.sha256(
        identifier.encode("utf-8")
    ).hexdigest()


# Atomically check and record authentication attempts

def consume_attempts(
    buckets,
    *,
    window_seconds=15 * 60,
    now=None,
):

    with connect_postgres() as connection:

        # Prevent simultaneous requests from
        # bypassing authentication rate limits.

        connection.execute(
            "SELECT pg_advisory_xact_lock(%s)",
            (RATE_LIMIT_LOCK_ID,)
        )

        current_time = (
            int(time.time())
            if now is None
            else now
        )

        cutoff = current_time - window_seconds

        # Remove records outside the rolling window.

        connection.execute("""
            DELETE FROM auth_attempts
            WHERE attempted_at <= %s
        """, (
            cutoff,
        ))

        retry_after = 0

        records = []

        # Check each applicable rate limit.

        for scope, identifier, limit in buckets:

            key_hash = hash_identifier(identifier)

            row = connection.execute("""
                SELECT attempted_at
                FROM auth_attempts
                WHERE scope = %s
                AND key_hash = %s
                ORDER BY attempted_at DESC
                LIMIT 1
                OFFSET %s
            """, (
                scope,
                key_hash,
                limit - 1,
            )).fetchone()

            if row is not None:

                available_at = (
                    row[0] + window_seconds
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

        # Reject the request if any applicable
        # rate limit has been exceeded.

        if retry_after > 0:

            return retry_after

        # Record permitted attempts in one transaction.

        with connection.cursor() as cursor:

            cursor.executemany("""
                INSERT INTO auth_attempts (
                    scope,
                    key_hash,
                    attempted_at
                )
                VALUES (%s, %s, %s)
            """, records)

        return None