import re
import sqlite3

from contextlib import closing
from threading import BoundedSemaphore

from argon2 import PasswordHasher, Type

from argon2.exceptions import (
    VerificationError,
    InvalidHashError,
)

from email_validator import (
    validate_email,
    EmailNotValidError,
)

from psycopg.errors import UniqueViolation

import database
import postgres_database
import postgres_users


# Password hashing configuration

password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)


# Limit concurrent password operations per process

MAX_CONCURRENT_PASSWORD_OPERATIONS = 2

password_operation_slots = BoundedSemaphore(
    MAX_CONCURRENT_PASSWORD_OPERATIONS
)


# Generate hashes within the concurrency limit

def hash_password_safely(password: str) -> str:

    with password_operation_slots:

        return password_hasher.hash(password)


# Dummy hash for unsuccessful account lookups

DUMMY_HASH = hash_password_safely(
    "dummy-password-not-associated-with-an-account"
)


# Custom authentication exceptions

class RegistrationError(ValueError):
    pass


class UserAlreadyExists(RegistrationError):
    pass


# Username validation

def normalize_username(username: str) -> str:

    username = username.strip()

    if not re.fullmatch(
        r"[A-Za-z0-9_]{3,32}",
        username
    ):

        raise RegistrationError(
            "Username must contain 3 to 32 letters, "
            "numbers or underscores."
        )

    return username.lower()


# Email validation

def normalize_email(email: str) -> str:

    try:

        result = validate_email(
            email.strip(),
            check_deliverability=False,
            allow_smtputf8=False,
        )

        return result.normalized.casefold()

    except EmailNotValidError as error:

        raise RegistrationError(
            "Enter a valid email address."
        ) from error


# Password validation

def validate_password(password: str) -> None:

    if len(password) < 15:

        raise RegistrationError(
            "Password must contain at least 15 characters."
        )

    if len(password) > 128:

        raise RegistrationError(
            "Password cannot exceed 128 characters."
        )


# Generate password hash

def hash_password(password: str) -> str:

    validate_password(password)

    return hash_password_safely(password)


# Verify password against a stored hash

def verify_password(
    password: str,
    password_hash: str
) -> bool:

    if len(password) > 128:

        return False

    try:

        with password_operation_slots:

            return password_hasher.verify(
                password_hash,
                password
            )

    except (
        VerificationError,
        InvalidHashError,
    ):

        return False


# Return safe user information

def public_user(user) -> dict:

    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "created_at": user["created_at"],
    }


# Register a new user

def register_user(
    username: str,
    email: str,
    password: str
) -> dict:

    username = normalize_username(username)

    email = normalize_email(email)

    password_hash = hash_password(password)

    try:

        # PostgreSQL registration

        if postgres_database.postgres_enabled():

            user = postgres_users.create_user(
                username,
                email,
                password_hash
            )

            return public_user(user)

        # SQLite registration

        with closing(database.connect()) as conn, conn:

            conn.row_factory = sqlite3.Row

            cursor = conn.execute("""
                INSERT INTO users (
                    username,
                    email,
                    password_hash
                )
                VALUES (?, ?, ?)
            """, (
                username,
                email,
                password_hash
            ))

            user = conn.execute("""
                SELECT *
                FROM users
                WHERE id = ?
            """, (
                cursor.lastrowid,
            )).fetchone()

            return public_user(user)

    except (
        sqlite3.IntegrityError,
        UniqueViolation,
    ) as error:

        raise UserAlreadyExists(
            "Unable to register with these account details."
        ) from error


# Retrieve a user by ID

def get_user_by_id(user_id: int):

    if postgres_database.postgres_enabled():

        user = postgres_users.get_user_by_id(
            user_id
        )

        if user is None:

            return None

        return public_user(user)

    with closing(database.connect()) as conn:

        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT
                id,
                username,
                email,
                created_at
            FROM users
            WHERE id = ?
        """, (
            user_id,
        )).fetchone()

        if user is None:

            return None

        return public_user(user)


# Authenticate using PostgreSQL storage

def authenticate_postgres_user(
    username: str,
    password: str
):

    user = postgres_users.get_user_by_username(
        username
    )

    # Reduce timing differences for unknown accounts.

    stored_hash = (
        user["password_hash"]
        if user is not None
        else DUMMY_HASH
    )

    valid_password = verify_password(
        password,
        stored_hash
    )

    if user is None or not valid_password:

        return None

    # Upgrade outdated password hashes safely.

    if password_hasher.check_needs_rehash(
        stored_hash
    ):

        updated_hash = hash_password_safely(
            password
        )

        postgres_users.update_password_hash(
            user["id"],
            stored_hash,
            updated_hash
        )

    return public_user(user)


# Authenticate using username and password

def authenticate_user(
    username: str,
    password: str
):

    try:

        username = normalize_username(username)

    except RegistrationError:

        return None

    if len(password) > 128:

        return None

    # PostgreSQL authentication

    if postgres_database.postgres_enabled():

        return authenticate_postgres_user(
            username,
            password
        )

    # SQLite authentication

    with closing(database.connect()) as conn:

        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (
            username,
        )).fetchone()

        # Perform a verification even when the user
        # does not exist to reduce timing differences.

        stored_hash = (
            user["password_hash"]
            if user is not None
            else DUMMY_HASH
        )

        valid_password = verify_password(
            password,
            stored_hash
        )

        if user is None or not valid_password:

            return None

        # Upgrade outdated password hashes if needed.

        if password_hasher.check_needs_rehash(
            stored_hash
        ):

            updated_hash = hash_password_safely(
                password
            )

            with conn:

                conn.execute("""
                    UPDATE users
                    SET password_hash = ?
                    WHERE id = ?
                    AND password_hash = ?
                """, (
                    updated_hash,
                    user["id"],
                    stored_hash
                ))

        return public_user(user)