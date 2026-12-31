import pytest

from contextlib import closing

import auth
import database


TEST_PASSWORD = "TemporaryDemoPassword123!"


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "auth_test.db"
    )

    database.initialize_database()


@pytest.fixture
def sample_user():

    return auth.register_user(
        username="alice",
        email="alice@example.com",
        password=TEST_PASSWORD
    )


def test_register_user():

    user = auth.register_user(
        username="Alice",
        email="Alice@example.com",
        password=TEST_PASSWORD
    )

    assert user["id"] > 0

    assert user["username"] == "alice"

    assert user["email"] == "alice@example.com"

    assert "password_hash" not in user

    assert "password" not in user


def test_password_stored_as_hash(sample_user):

    with closing(database.connect()) as conn:

        stored_hash = conn.execute("""
            SELECT password_hash
            FROM users
            WHERE id = ?
        """, (
            sample_user["id"],
        )).fetchone()[0]

    assert stored_hash != TEST_PASSWORD

    assert stored_hash.startswith("$argon2id$")

    assert auth.verify_password(
        TEST_PASSWORD,
        stored_hash
    )


def test_successful_authentication(sample_user):

    user = auth.authenticate_user(
        "ALICE",
        TEST_PASSWORD
    )

    assert user is not None

    assert user["id"] == sample_user["id"]

    assert "password_hash" not in user


def test_incorrect_password(sample_user):

    assert auth.authenticate_user(
        "alice",
        "IncorrectPassword"
    ) is None


def test_unknown_user():

    assert auth.authenticate_user(
        "unknown_user",
        TEST_PASSWORD
    ) is None


def test_duplicate_username(sample_user):

    with pytest.raises(auth.UserAlreadyExists):

        auth.register_user(
            "ALICE",
            "another@example.com",
            TEST_PASSWORD
        )


def test_duplicate_email(sample_user):

    with pytest.raises(auth.UserAlreadyExists):

        auth.register_user(
            "another_user",
            "ALICE@example.com",
            TEST_PASSWORD
        )


def test_invalid_username():

    with pytest.raises(auth.RegistrationError):

        auth.register_user(
            "invalid username!",
            "user@example.com",
            TEST_PASSWORD
        )


def test_invalid_email():

    with pytest.raises(auth.RegistrationError):

        auth.register_user(
            "valid_user",
            "invalid-email",
            TEST_PASSWORD
        )


def test_short_password():

    with pytest.raises(auth.RegistrationError):

        auth.register_user(
            "valid_user",
            "user@example.com",
            "short"
        )


def test_excessively_long_password():

    with pytest.raises(auth.RegistrationError):

        auth.hash_password("a" * 129)


def test_unique_password_salts():

    first_hash = auth.hash_password(
        TEST_PASSWORD
    )

    second_hash = auth.hash_password(
        TEST_PASSWORD
    )

    assert first_hash != second_hash

    assert auth.verify_password(
        TEST_PASSWORD,
        first_hash
    )

    assert auth.verify_password(
        TEST_PASSWORD,
        second_hash
    )


def test_invalid_password_hash():

    assert auth.verify_password(
        TEST_PASSWORD,
        "invalid-hash"
    ) is False


def test_get_user_by_id(sample_user):

    user = auth.get_user_by_id(
        sample_user["id"]
    )

    assert user is not None

    assert user["username"] == "alice"

    assert "password_hash" not in user

    assert auth.get_user_by_id(99999) is None


def test_password_whitespace_preserved():

    password = "  TemporaryPassword123!  "

    password_hash = auth.hash_password(
        password
    )

    assert auth.verify_password(
        password,
        password_hash
    )

    assert not auth.verify_password(
        password.strip(),
        password_hash
    )