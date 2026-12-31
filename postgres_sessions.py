from psycopg.rows import dict_row

from postgres_database import connect_postgres


# Serialize session transactions across application
# processes using a PostgreSQL advisory lock.

SESSION_LOCK_ID = 2026123102


def lock_sessions(connection):

    connection.execute(
        "SELECT pg_advisory_xact_lock(%s)",
        (SESSION_LOCK_ID,)
    )


# Create a session using an existing token hash

def create_session(
    user_id,
    token_hash,
    created_at,
    expires_at,
    idle_cutoff,
):

    with connect_postgres() as connection:

        lock_sessions(connection)

        connection.execute("""
            DELETE FROM sessions
            WHERE expires_at <= %s
            OR last_seen_at <= %s
        """, (
            created_at,
            idle_cutoff,
        ))

        connection.execute("""
            INSERT INTO sessions (
                user_id,
                token_hash,
                created_at,
                expires_at,
                last_seen_at
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            user_id,
            token_hash,
            created_at,
            expires_at,
            created_at,
        ))


# Validate a session and refresh its activity

def get_session_user(
    token_hash,
    current_time,
    idle_cutoff,
):

    with connect_postgres() as connection:

        lock_sessions(connection)

        # Remove invalid sessions.

        connection.execute("""
            DELETE FROM sessions
            WHERE token_hash = %s
            AND (
                expires_at <= %s
                OR last_seen_at <= %s
            )
        """, (
            token_hash,
            current_time,
            idle_cutoff,
        ))

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            # Refresh activity and retrieve the
            # authenticated user atomically.

            cursor.execute("""
                UPDATE sessions
                SET last_seen_at = GREATEST(
                    sessions.last_seen_at,
                    %s
                )
                FROM users
                WHERE sessions.user_id = users.id
                AND sessions.token_hash = %s
                AND sessions.expires_at > %s
                AND sessions.last_seen_at > %s

                RETURNING
                    users.id,
                    users.username,
                    users.email,
                    TO_CHAR(
                        users.created_at AT TIME ZONE 'UTC',
                        'YYYY-MM-DD HH24:MI:SS'
                    ) AS created_at
            """, (
                current_time,
                token_hash,
                current_time,
                idle_cutoff,
            ))

            return cursor.fetchone()


# Revoke an individual session

def delete_session(token_hash):

    with connect_postgres() as connection:

        lock_sessions(connection)

        cursor = connection.execute("""
            DELETE FROM sessions
            WHERE token_hash = %s
        """, (
            token_hash,
        ))

        return cursor.rowcount > 0


# Revoke every session belonging to a user

def revoke_user_sessions(user_id):

    with connect_postgres() as connection:

        lock_sessions(connection)

        cursor = connection.execute("""
            DELETE FROM sessions
            WHERE user_id = %s
        """, (
            user_id,
        ))

        return cursor.rowcount


# Remove expired and inactive sessions

def purge_expired_sessions(
    current_time,
    idle_cutoff,
):

    with connect_postgres() as connection:

        lock_sessions(connection)

        cursor = connection.execute("""
            DELETE FROM sessions
            WHERE expires_at <= %s
            OR last_seen_at <= %s
        """, (
            current_time,
            idle_cutoff,
        ))

        return cursor.rowcount