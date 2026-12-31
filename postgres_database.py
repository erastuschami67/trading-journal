import os

import certifi
import psycopg

from psycopg.conninfo import conninfo_to_dict


DATABASE_URL_ENV = "TRADING_JOURNAL_DATABASE_URL"


class DatabaseConfigurationError(RuntimeError):
    pass


# Read the PostgreSQL connection URL

def get_database_url():

    return os.getenv(
        DATABASE_URL_ENV,
        ""
    ).strip()


# Check whether PostgreSQL is configured

def postgres_enabled():

    return bool(get_database_url())


# Connect securely to PostgreSQL

def connect_postgres(database_url=None):

    url = (
        get_database_url()
        if database_url is None
        else database_url.strip()
    )

    if not url:

        raise DatabaseConfigurationError(
            "PostgreSQL database URL is missing."
        )

    if not url.startswith(
        ("postgresql://", "postgres://")
    ):

        raise DatabaseConfigurationError(
            "Invalid PostgreSQL database URL."
        )

    try:

        parameters = conninfo_to_dict(url)

    except psycopg.ProgrammingError:

        raise DatabaseConfigurationError(
            "Invalid PostgreSQL connection configuration."
        ) from None

    host = parameters.get("host", "")

    if not host:

        raise DatabaseConfigurationError(
            "PostgreSQL database host is missing."
        )

    environment = os.getenv(
        "TRADING_JOURNAL_ENV",
        "development"
    ).strip().lower()

    local_connection = (
        environment == "development"
        and host in ("localhost", "127.0.0.1", "::1")
        and parameters.get("sslmode") == "disable"
        and not parameters.get("hostaddr")
    )

    if local_connection:

        return psycopg.connect(
            url,
            connect_timeout=15,
            sslmode="disable",
            channel_binding="disable",
        )

    # Verify remote server certificates using
    # a portable trusted CA certificate bundle.

    return psycopg.connect(
        url,
        connect_timeout=15,
        sslmode="verify-full",
        sslrootcert=certifi.where(),
        channel_binding="require",
    )