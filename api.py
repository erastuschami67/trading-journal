import json
import math

from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
)

from fastapi.exceptions import RequestValidationError

from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import JSONResponse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from analytics import (
    calculate_statistics,
    calculate_advanced_statistics,
)

from calculator import calculate_position_size

from exporter import build_trades_csv

from database import (
    initialize_database,
    get_trades,
    save_trade,
    get_trade_profits,
    search_trades,
    delete_trade,
    get_trade_by_id,
    update_trade,
)

from auth_api import (
    router as authentication_router,
    get_current_user,
    get_allowed_origins,
    require_csrf,
)

from sessions import initialize_sessions

from rate_limiter import initialize_rate_limits

from request_limits import AuthenticationRequestLimitMiddleware

from auth_events import log_auth_event

from production_config import validate_runtime_configuration

from trade import JOURNAL_FIELDS, Trade


# Main API router

router = APIRouter()


# Authenticated user dependency

CurrentUser = Annotated[
    dict,
    Depends(get_current_user)
]


# Trade request model

class TradeCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    symbol: str

    direction: Literal["buy", "sell"]

    entry: float = Field(gt=0, allow_inf_nan=False)

    stop_loss: float = Field(gt=0, allow_inf_nan=False)

    take_profit: float = Field(gt=0, allow_inf_nan=False)

    quantity: float = Field(gt=0, allow_inf_nan=False)

    exit_price: float = Field(gt=0, allow_inf_nan=False)

    strategy: str | None = Field(
        default=None, max_length=120, strict=True
    )

    timeframe: str | None = Field(
        default=None, max_length=32, strict=True
    )

    trading_session: str | None = Field(
        default=None, max_length=40, strict=True
    )

    setup_tags: list[
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True,
                min_length=1,
                max_length=40,
                strict=True,
            ),
        ]
    ] = Field(default_factory=list, max_length=20)

    plan_followed: Literal["yes", "no", "partial"] | None = None

    notes: str | None = Field(
        default=None, max_length=4000, strict=True
    )

    @field_validator(
        "strategy", "timeframe", "trading_session", "notes",
        mode="before",
    )
    @classmethod
    def normalize_journal_text(cls, value):

        if isinstance(value, str):
            value = value.strip()
            cls.validate_journal_text(value)
            return value or None

        return value

    @staticmethod
    def validate_journal_text(value):

        if "\x00" in value:
            raise ValueError(
                "Journal text contains invalid characters."
            )

        try:
            value.encode("utf-8")

        except UnicodeEncodeError:
            raise ValueError(
                "Journal text contains invalid Unicode."
            ) from None

    @field_validator("setup_tags")
    @classmethod
    def validate_setup_tags(cls, values):

        for value in values:
            cls.validate_journal_text(value)

        return values

    def journal_details(self):

        return self.model_dump(
            include=set(JOURNAL_FIELDS),
            exclude_unset=True,
        )

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str) -> str:

        value = value.strip().upper()

        if not value:

            raise ValueError(
                "Symbol cannot be empty."
            )

        return value

    @model_validator(mode="after")
    def validate_trade_levels(self):

        if self.direction == "buy":

            if not self.stop_loss < self.entry < self.take_profit:

                raise ValueError(
                    "Invalid buy trade levels."
                )

        if self.direction == "sell":

            if not self.take_profit < self.entry < self.stop_loss:

                raise ValueError(
                    "Invalid sell trade levels."
                )

        return self


# Position size calculator request model

class PositionSizeRequest(BaseModel):

    account_balance: float = Field(
        gt=0,
        allow_inf_nan=False,
    )

    risk_percentage: float = Field(
        gt=0,
        le=100,
        allow_inf_nan=False,
    )

    entry: float = Field(
        gt=0,
        allow_inf_nan=False,
    )

    stop_loss: float = Field(
        gt=0,
        allow_inf_nan=False,
    )

    take_profit: float = Field(
        gt=0,
        allow_inf_nan=False,
    )

    direction: Literal["buy", "sell"]


# Trade export request model

class TradeExportRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    trade_ids: list[
        Annotated[int, Field(gt=0, strict=True)]
    ]


# Application lifespan

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    initialize_sessions()

    initialize_rate_limits()

    yield


# Public root endpoint

@router.get("/")
def root() -> dict:

    return {
        "message": "Welcome to the Trading Journal API",
        "version": "2.0.0-dev",
    }


# Public health endpoint

@router.get("/health")
def health_check() -> dict:

    return {
        "status": "healthy",
    }


def serialize_trade(trade):

    result = dict(trade)
    result["setup_tags"] = json.loads(result["setup_tags"])
    return result


# Retrieve the authenticated user's trades

@router.get("/trades")
def list_trades(
    user: CurrentUser,
) -> list[dict]:

    trades = get_trades(
        user_id=user["id"]
    )

    return [
        serialize_trade(trade)
        for trade in trades
    ]


# Create a trade for the authenticated user

@router.post(
    "/trades",
    status_code=201,
    dependencies=[Depends(require_csrf)],
)
def create_trade(
    data: TradeCreate,
    user: CurrentUser,
) -> dict:

    trade = Trade(
        symbol=data.symbol,
        direction=data.direction,
        entry=data.entry,
        stop_loss=data.stop_loss,
        take_profit=data.take_profit,
        quantity=data.quantity,
    )

    save_trade(
        trade,
        data.exit_price,
        user_id=user["id"],
        journal=data.journal_details(),
    )

    return {
        "message": "Trade created successfully.",
        "symbol": trade.symbol,
        "direction": trade.direction,
        "profit_loss": trade.profit_loss(
            data.exit_price
        ),
        "risk_reward": trade.risk_reward(),
    }


# Create downloadable CSV response

def create_csv_response(
    trades,
    filename="trades_export.csv",
) -> Response:

    content = build_trades_csv(trades)

    return Response(
        content=content,
        media_type="text/csv",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"',

            "Cache-Control": "no-store",
        },
    )


# Export all trades belonging to the current user

@router.get(
    "/trades/export",
    tags=["Export"],
    response_class=Response,
    responses={
        200: {
            "description": "CSV file download",
            "content": {
                "text/csv": {},
            },
        },
    },
)
def export_all_trades(
    user: CurrentUser,
) -> Response:

    trades = get_trades(
        user_id=user["id"]
    )

    return create_csv_response(
        trades,
        filename="trades_export.csv",
    )


# Export selected trades belonging to the current user

@router.post(
    "/trades/export",
    tags=["Export"],
    response_class=Response,
    dependencies=[Depends(require_csrf)],
    responses={
        200: {
            "description": "Filtered CSV file download",
            "content": {
                "text/csv": {},
            },
        },
    },
)
def export_selected_trades(
    data: TradeExportRequest,
    user: CurrentUser,
) -> Response:

    trade_ids = list(
        dict.fromkeys(data.trade_ids)
    )

    if not trade_ids:

        return create_csv_response(
            [],
            filename="filtered_trades_export.csv",
        )

    trades = get_trades(
        user_id=user["id"]
    )

    trades_by_id = {
        trade["id"]: trade
        for trade in trades
    }

    missing_ids = [
        trade_id
        for trade_id in trade_ids
        if trade_id not in trades_by_id
    ]

    if missing_ids:

        raise HTTPException(
            status_code=409,
            detail=(
                "Some selected trades no longer exist. "
                "Refresh the trade journal and try again."
            ),
        )

    selected_trades = [
        trades_by_id[trade_id]
        for trade_id in trade_ids
    ]

    return create_csv_response(
        selected_trades,
        filename="filtered_trades_export.csv",
    )


# Retrieve a specific owned trade

@router.get("/trades/{trade_id}")
def retrieve_trade(
    trade_id: int,
    user: CurrentUser,
):

    trade = get_trade_by_id(
        trade_id,
        user_id=user["id"],
    )

    if trade is None:

        raise HTTPException(
            status_code=404,
            detail="Trade not found.",
        )

    return serialize_trade(trade)


# Update an owned trade

@router.put(
    "/trades/{trade_id}",
    dependencies=[Depends(require_csrf)],
)
def edit_trade(
    trade_id: int,
    data: TradeCreate,
    user: CurrentUser,
) -> dict:

    trade = Trade(
        symbol=data.symbol,
        direction=data.direction,
        entry=data.entry,
        stop_loss=data.stop_loss,
        take_profit=data.take_profit,
        quantity=data.quantity,
    )

    updated = update_trade(
        trade_id,
        trade.symbol,
        trade.direction,
        trade.entry,
        trade.stop_loss,
        trade.take_profit,
        trade.quantity,
        data.exit_price,
        trade.profit_loss(data.exit_price),
        trade.risk_reward(),
        user_id=user["id"],
        journal=data.journal_details(),
    )

    if not updated:

        raise HTTPException(
            status_code=404,
            detail="Trade not found.",
        )

    return {
        "message": "Trade updated successfully.",
        "trade_id": trade_id,
        "symbol": trade.symbol,
        "direction": trade.direction,
        "profit_loss": trade.profit_loss(
            data.exit_price
        ),
        "risk_reward": trade.risk_reward(),
    }


# Delete an owned trade

@router.delete(
    "/trades/{trade_id}",
    dependencies=[Depends(require_csrf)],
)
def remove_trade(
    trade_id: int,
    user: CurrentUser,
) -> dict:

    deleted = delete_trade(
        trade_id,
        user_id=user["id"],
    )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Trade not found.",
        )

    return {
        "message": "Trade deleted successfully.",
    }


# Serialize statistics safely

def serialize_statistics(
    statistics: dict
) -> dict:

    return {
        key: None
        if isinstance(value, float)
        and not math.isfinite(value)
        else value
        for key, value in statistics.items()
    }


# Private analytics summary

@router.get(
    "/analytics/summary",
    tags=["Analytics"],
)
def analytics_summary(
    user: CurrentUser,
) -> dict:

    profits = get_trade_profits(
        user_id=user["id"]
    )

    statistics = calculate_statistics(
        profits
    )

    return serialize_statistics(
        statistics
    )


# Private advanced analytics

@router.get(
    "/analytics/advanced",
    tags=["Analytics"],
)
def analytics_advanced(
    user: CurrentUser,
) -> dict:

    profits = get_trade_profits(
        user_id=user["id"]
    )

    return calculate_advanced_statistics(
        profits
    )


# Private equity curve

@router.get(
    "/analytics/equity-curve",
    tags=["Analytics"],
)
def analytics_equity_curve(
    user: CurrentUser,
) -> dict:

    profits = get_trade_profits(
        user_id=user["id"]
    )

    statistics = calculate_advanced_statistics(
        profits
    )

    return {
        "equity_curve": statistics["equity_curve"],
    }


# Private analytics by trading symbol

@router.get(
    "/analytics/symbol/{symbol}",
    tags=["Analytics"],
)
def analytics_by_symbol(
    symbol: str,
    user: CurrentUser,
) -> dict:

    symbol = symbol.strip().upper()

    trades = search_trades(
        symbol,
        user_id=user["id"],
    )

    profits = [
        trade["profit_loss"]
        for trade in trades
    ]

    statistics = calculate_statistics(
        profits
    )

    return {
        "symbol": symbol,
        **serialize_statistics(statistics),
    }


# Public position size calculator
# Does not access account-specific records

@router.post(
    "/calculator/position-size",
    tags=["Calculator"],
)
def position_size_calculator(
    data: PositionSizeRequest,
) -> dict:

    try:

        return calculate_position_size(
            account_balance=data.account_balance,
            risk_percentage=data.risk_percentage,
            entry=data.entry,
            stop_loss=data.stop_loss,
            take_profit=data.take_profit,
            direction=data.direction,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error


# Application factory

def create_app() -> FastAPI:

    production = validate_runtime_configuration()

    application = FastAPI(
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
        title="Trading Journal API",
        description=(
            "Authenticated REST API for trading journal "
            "and performance analytics."
        ),
        version="2.0.0-dev",
        lifespan=lifespan,
    )

    # Cross-origin resource sharing configuration

    application.add_middleware(
        AuthenticationRequestLimitMiddleware
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=get_allowed_origins(),
        allow_credentials=True,
        allow_methods=[
            "GET",
            "POST",
            "PUT",
            "DELETE",
        ],
        allow_headers=[
            "Content-Type",
            "X-CSRF-Protection",
        ],
        expose_headers=[
            "Content-Disposition",
        ],
    )

    # Apply HTTP security response headers

    @application.middleware("http")
    async def apply_security_headers(
        request: Request,
        call_next,
    ):

        response = await call_next(request)

        # Prevent sensitive HTTP response caching

        response.headers["Cache-Control"] = "no-store"

        # Prevent MIME-type sniffing

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        # Prevent embedding in frames

        response.headers["X-Frame-Options"] = "DENY"

        # Restrict referrer information

        response.headers["Referrer-Policy"] = (
            "no-referrer"
        )

        # Disable unnecessary browser capabilities

        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )

        # Record approved authentication events

        log_auth_event(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
        )

        return response

    # Remove submitted values from validation errors

    @application.exception_handler(
        RequestValidationError
    )
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ):

        if request.url.path.startswith("/auth/"):

            return JSONResponse(
                status_code=422,
                content={
                    "detail": "Invalid authentication request.",
                },
                headers={
                    "Cache-Control": "no-store",
                },
            )

        safe_errors = [
            {
                "loc": list(error.get("loc", [])),
                "msg": error.get(
                    "msg",
                    "Validation error"
                ),
                "type": error.get(
                    "type",
                    "validation_error"
                ),
            }
            for error in exc.errors()
        ]

        return JSONResponse(
            status_code=422,
            content={
                "detail": safe_errors,
            },
            headers={
                "Cache-Control": "no-store",
            },
        )

    # Register application routers

    application.include_router(
        authentication_router
    )

    application.include_router(router)

    return application


# Main application instance

app = create_app()