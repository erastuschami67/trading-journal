import json
import logging

from datetime import datetime, timezone


# Use the application's Uvicorn logging configuration.

logger = logging.getLogger("uvicorn.error.auth")


# Approved authentication event definitions.

AUTH_EVENTS = {
    "/auth/login": {
        200: "auth.login.success",
        401: "auth.login.failure",
        403: "auth.login.security_rejected",
        413: "auth.login.body_too_large",
        415: "auth.login.unsupported_media_type",
        422: "auth.login.validation_failed",
        429: "auth.login.rate_limited",
    },

    "/auth/register": {
        201: "auth.register.success",
        403: "auth.register.security_rejected",
        409: "auth.register.conflict",
        413: "auth.register.body_too_large",
        415: "auth.register.unsupported_media_type",
        422: "auth.register.validation_failed",
        429: "auth.register.rate_limited",
    },

    "/auth/logout": {
        204: "auth.logout.completed",
        403: "auth.logout.security_rejected",
    },

    "/auth/logout-all": {
        204: "auth.logout_all.completed",
        401: "auth.logout_all.unauthenticated",
        403: "auth.logout_all.security_rejected",
    },
}


# Record approved authentication events.

def log_auth_event(
    method: str,
    path: str,
    status_code: int,
) -> None:

    if method != "POST":

        return

    normalized_path = path.rstrip("/")

    endpoint_events = AUTH_EVENTS.get(
        normalized_path
    )

    if endpoint_events is None:

        return

    event_name = endpoint_events.get(
        status_code
    )

    if event_name is None:

        return

    # Only approved metadata is included.

    record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds"),

        "event": event_name,

        "status_code": status_code,

        "outcome": (
            "success"
            if status_code < 400
            else "rejected"
        ),
    }

    message = json.dumps(
        record,
        ensure_ascii=True,
        separators=(",", ":"),
    )

    if status_code >= 400:

        logger.warning(message)

    else:

        logger.info(message)