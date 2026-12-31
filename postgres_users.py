from psycopg.rows import dict_row

from postgres_database import connect_postgres


PUBLIC_USER_COLUMNS = """
    id,
    username,
    email,
    TO_CHAR(
        created_at AT TIME ZONE 'UTC',
        'YYYY-MM-DD HH24:MI:SS'
    ) AS created_at
"""


# Create a user with an existing password hash

def create_user(
    username,
    email,
    password_hash
):

    with connect_postgres() as connection:

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                f"""
                INSERT INTO users (
                    username,
                    email,
                    password_hash
                )
                VALUES (%s, %s, %s)
                RETURNING {PUBLIC_USER_COLUMNS}
                """,
                (
                    username,
                    email,
                    password_hash,
                )
            )

            return cursor.fetchone()


# Retrieve public user information by ID

def get_user_by_id(user_id):

    with connect_postgres() as connection:

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                f"""
                SELECT {PUBLIC_USER_COLUMNS}
                FROM users
                WHERE id = %s
                """,
                (user_id,)
            )

            return cursor.fetchone()


# Retrieve authentication information by username

def get_user_by_username(username):

    with connect_postgres() as connection:

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                f"""
                SELECT
                    {PUBLIC_USER_COLUMNS},
                    password_hash
                FROM users
                WHERE LOWER(username) = LOWER(%s)
                """,
                (username,)
            )

            return cursor.fetchone()


# Safely update an outdated password hash

def update_password_hash(
    user_id,
    current_hash,
    updated_hash
):

    with connect_postgres() as connection:

        cursor = connection.execute("""
            UPDATE users
            SET password_hash = %s
            WHERE id = %s
            AND password_hash = %s
        """, (
            updated_hash,
            user_id,
            current_hash,
        ))

        return cursor.rowcount > 0