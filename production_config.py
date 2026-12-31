import os
import re

from urllib.parse import urlsplit


# Production configuration exception.

class ConfigurationError(RuntimeError):

    pass


# Determine the application environment.

def get_environment() -> str:

    environment = os.getenv(
        "TRADING_JOURNAL_ENV",
        "development"
    ).strip().lower()

    if environment not in {
        "development",
        "production",
    }:

        raise ConfigurationError(
            "Invalid application environment."
        )

    return environment


# Validate a canonical HTTPS origin.

def validate_production_origin(
    origin: str
) -> None:

    error_message = (
        "Production requires a valid HTTPS origin."
    )

    if not origin or any(
        character.isspace()
        or ord(character) < 32
        for character in origin
    ):

        raise ConfigurationError(error_message)

    try:

        parsed = urlsplit(origin)

        hostname = parsed.hostname

        port = parsed.port

    except ValueError as error:

        raise ConfigurationError(
            error_message
        ) from error

    if (
        parsed.scheme != "https"
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or "?" in origin
        or "#" in origin
    ):

        raise ConfigurationError(error_message)

    # Restrict hosts to canonical ASCII DNS names
    # or dotted IPv4-style addresses.

    labels = hostname.split(".")

    if (
        len(labels) < 2
        or any(
            not re.fullmatch(
                r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                label
            )
            for label in labels
        )
    ):

        raise ConfigurationError(error_message)

    if port is not None and not 1 <= port <= 65535:

        raise ConfigurationError(error_message)

    # Browsers omit the default HTTPS port.

    canonical_origin = f"https://{hostname}"

    if port is not None and port != 443:

        canonical_origin += f":{port}"

    if origin.removesuffix("/") != canonical_origin:

        raise ConfigurationError(error_message)


# Validate the environment before creating the API.

def validate_runtime_configuration() -> bool:

    environment = get_environment()

    if environment == "development":

        return False

    local_dev = os.getenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        "0"
    )

    if local_dev != "0":

        raise ConfigurationError(
            "Local development mode is prohibited in production."
        )

    origin = os.getenv(
        "TRADING_JOURNAL_ORIGIN",
        ""
    )

    validate_production_origin(origin)

    return True