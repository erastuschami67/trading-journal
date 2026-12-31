import os

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
)

import auth
import sessions
import rate_limiter


# Authentication router

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# Environment configuration

def local_development() -> bool:

    return (
        os.getenv(
            "TRADING_JOURNAL_LOCAL_DEV",
            "0"
        ) == "1"
    )


def get_allowed_origins() -> list[str]:

    origins = set()

    configured_origin = os.getenv(
        "TRADING_JOURNAL_ORIGIN",
        ""
    ).strip().rstrip("/")

    if configured_origin.startswith("https://"):

        origins.add(configured_origin)

    if local_development():

        origins.update([
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ])

    return sorted(origins)


# Registration request model

class RegisterRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    username: str = Field(
        min_length=3,
        max_length=32,
    )

    email: str = Field(
        min_length=3,
        max_length=320,
    )

    password: SecretStr = Field(
        max_length=128,
    )


# Login request model

class LoginRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    username: str = Field(
        min_length=1,
        max_length=32,
    )

    password: SecretStr = Field(
        max_length=128,
    )


# Public user response model

class UserResponse(BaseModel):

    id: int

    username: str

    email: str

    created_at: str


# CSRF protection

def require_csrf(
    request: Request,
    csrf_protection: str | None = Header(
        default=None,
        alias="X-CSRF-Protection",
    ),
):

    if csrf_protection != "1":

        raise HTTPException(
            status_code=403,
            detail="Request security validation failed.",
        )

    origin = request.headers.get("origin")

    if (
        origin is not None
        and origin not in get_allowed_origins()
    ):

        raise HTTPException(
            status_code=403,
            detail="Request origin is not allowed.",
        )


# Authentication rate limiting helpers

def get_client_ip(request: Request) -> str:

    if request.client is None:

        return "unknown"

    return request.client.host


def enforce_rate_limit(
    retry_after: int | None,
) -> None:

    if retry_after is not None:

        raise HTTPException(
            status_code=429,
            detail=(
                "Too many authentication attempts. "
                "Please try again later."
            ),
            headers={
                "Retry-After": str(retry_after),
                "Cache-Control": "no-store",
            },
        )


# Retrieve the authenticated user

def get_current_user(
    request: Request,
    response: Response,
) -> dict:

    response.headers["Cache-Control"] = "no-store"

    token = request.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    user = sessions.get_session_user(token)

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={
                "Cache-Control": "no-store",
            },
        )

    return user


# Register a new user

@router.post(
    "/register",
    status_code=201,
    response_model=UserResponse,
    dependencies=[Depends(require_csrf)],
)
def register(
    data: RegisterRequest,
    request: Request,
    response: Response,
):

    response.headers["Cache-Control"] = "no-store"

    enforce_rate_limit(
        rate_limiter.check_registration_attempt(
            get_client_ip(request)
        )
    )

    try:

        return auth.register_user(
            username=data.username,
            email=data.email,
            password=data.password.get_secret_value(),
        )

    except auth.UserAlreadyExists as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except auth.RegistrationError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error


# Authenticate a user

@router.post(
    "/login",
    response_model=UserResponse,
    dependencies=[Depends(require_csrf)],
)
def login(
    data: LoginRequest,
    request: Request,
    response: Response,
):

    response.headers["Cache-Control"] = "no-store"

    enforce_rate_limit(
        rate_limiter.check_login_attempt(
            username=data.username,
            client_ip=get_client_ip(request),
        )
    )

    user = auth.authenticate_user(
        username=data.username,
        password=data.password.get_secret_value(),
    )

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password.",
            headers={
                "Cache-Control": "no-store",
            },
        )

    # Create a fresh session after successful login

    token = sessions.create_session(
        user["id"]
    )

    # Revoke the previous session if present

    previous_token = request.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    if previous_token:

        sessions.delete_session(
            previous_token
        )

    # Return token through an HTTP-only cookie

    response.set_cookie(
        key=sessions.SESSION_COOKIE_NAME,
        value=token,
        max_age=sessions.SESSION_DURATION,
        httponly=True,
        secure=not local_development(),
        samesite="strict",
        path="/",
    )

    return user


# Retrieve current account

@router.get(
    "/me",
    response_model=UserResponse,
)
def current_account(
    user: dict = Depends(get_current_user),
):

    return user


# Log out and revoke session

@router.post(
    "/logout",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(require_csrf)],
)
def logout(request: Request):

    token = request.cookies.get(
        sessions.SESSION_COOKIE_NAME
    )

    if token:

        sessions.delete_session(token)

    response = Response(
        status_code=204
    )

    response.headers["Cache-Control"] = "no-store"

    response.delete_cookie(
        key=sessions.SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=not local_development(),
        samesite="strict",
    )

    return response


# Revoke all sessions belonging to the current account

@router.post(
    "/logout-all",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(require_csrf)],
)
def logout_all(
    user: dict = Depends(get_current_user),
):

    sessions.revoke_user_sessions(
        user["id"]
    )

    response = Response(
        status_code=204
    )

    response.headers["Cache-Control"] = "no-store"

    response.delete_cookie(
        key=sessions.SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=not local_development(),
        samesite="strict",
    )

    return response