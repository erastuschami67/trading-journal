import math

from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from pydantic import (
    BaseModel,
    Field,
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

from trade import Trade


# Trade request model

class TradeCreate(BaseModel):

    symbol: str

    direction: Literal["buy", "sell"]

    entry: float = Field(gt=0, allow_inf_nan=False)

    stop_loss: float = Field(gt=0, allow_inf_nan=False)

    take_profit: float = Field(gt=0, allow_inf_nan=False)

    quantity: float = Field(gt=0, allow_inf_nan=False)

    exit_price: float = Field(gt=0, allow_inf_nan=False)

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str) -> str:

        value = value.strip().upper()

        if not value:
            raise ValueError("Symbol cannot be empty.")

        return value

    @model_validator(mode="after")
    def validate_trade_levels(self):

        if self.direction == "buy":

            if not self.stop_loss < self.entry < self.take_profit:
                raise ValueError("Invalid buy trade levels.")

        if self.direction == "sell":

            if not self.take_profit < self.entry < self.stop_loss:
                raise ValueError("Invalid sell trade levels.")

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

    trade_ids: list[
        Annotated[int, Field(gt=0, strict=True)]
    ]


# Application lifespan

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    yield


# FastAPI application

app = FastAPI(
    title="Trading Journal API",
    description="REST API for trading journal and performance analytics.",
    version="2.0.0-dev",
    lifespan=lifespan,
)


# CORS configuration

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "Content-Disposition",
    ],
)


# Root endpoint

@app.get("/")
def root() -> dict:

    return {
        "message": "Welcome to the Trading Journal API",
        "version": "2.0.0-dev",
    }


# Health check endpoint

@app.get("/health")
def health_check() -> dict:

    return {
        "status": "healthy",
    }


# Retrieve all trades

@app.get("/trades")
def list_trades() -> list[dict]:

    trades = get_trades()

    return [dict(trade) for trade in trades]


# Create a new trade

@app.post("/trades", status_code=201)
def create_trade(data: TradeCreate) -> dict:

    trade = Trade(
        symbol=data.symbol,
        direction=data.direction,
        entry=data.entry,
        stop_loss=data.stop_loss,
        take_profit=data.take_profit,
        quantity=data.quantity,
    )

    save_trade(trade, data.exit_price)

    return {
        "message": "Trade created successfully.",
        "symbol": trade.symbol,
        "direction": trade.direction,
        "profit_loss": trade.profit_loss(data.exit_price),
        "risk_reward": trade.risk_reward(),
    }


# Generate downloadable CSV response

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


# Export all trades

@app.get(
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
def export_all_trades() -> Response:

    trades = get_trades()

    return create_csv_response(
        trades,
        filename="trades_export.csv",
    )


# Export selected or filtered trades

@app.post(
    "/trades/export",
    tags=["Export"],
    response_class=Response,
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
) -> Response:

    # Remove duplicate IDs while preserving order

    trade_ids = list(
        dict.fromkeys(data.trade_ids)
    )

    # An empty selection returns a header-only CSV

    if not trade_ids:

        return create_csv_response(
            [],
            filename="filtered_trades_export.csv",
        )

    # Retrieve existing trades

    trades = get_trades()

    trades_by_id = {
        trade["id"]: trade
        for trade in trades
    }

    # Detect trades that no longer exist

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

    # Preserve the requested trade order

    selected_trades = [
        trades_by_id[trade_id]
        for trade_id in trade_ids
    ]

    return create_csv_response(
        selected_trades,
        filename="filtered_trades_export.csv",
    )


# Retrieve a specific trade

@app.get("/trades/{trade_id}")
def retrieve_trade(trade_id: int):

    trade = get_trade_by_id(trade_id)

    if trade is None:

        raise HTTPException(
            status_code=404,
            detail="Trade not found.",
        )

    return dict(trade)


# Update an existing trade

@app.put("/trades/{trade_id}")
def edit_trade(
    trade_id: int,
    data: TradeCreate,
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
        "profit_loss": trade.profit_loss(data.exit_price),
        "risk_reward": trade.risk_reward(),
    }


# Delete a trade

@app.delete("/trades/{trade_id}")
def remove_trade(trade_id: int) -> dict:

    deleted = delete_trade(trade_id)

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Trade not found.",
        )

    return {
        "message": "Trade deleted successfully.",
        "trade_id": trade_id,
    }


# Serialize statistics safely

def serialize_statistics(statistics: dict) -> dict:

    return {
        key: None
        if isinstance(value, float)
        and not math.isfinite(value)
        else value
        for key, value in statistics.items()
    }


# Analytics summary endpoint

@app.get(
    "/analytics/summary",
    tags=["Analytics"],
)
def analytics_summary() -> dict:

    profits = get_trade_profits()

    statistics = calculate_statistics(profits)

    return serialize_statistics(statistics)


# Advanced analytics endpoint

@app.get(
    "/analytics/advanced",
    tags=["Analytics"],
)
def analytics_advanced() -> dict:

    profits = get_trade_profits()

    return calculate_advanced_statistics(profits)


# Equity curve endpoint

@app.get(
    "/analytics/equity-curve",
    tags=["Analytics"],
)
def analytics_equity_curve() -> dict:

    profits = get_trade_profits()

    statistics = calculate_advanced_statistics(profits)

    return {
        "equity_curve": statistics["equity_curve"],
    }


# Analytics by trading symbol

@app.get(
    "/analytics/symbol/{symbol}",
    tags=["Analytics"],
)
def analytics_by_symbol(symbol: str) -> dict:

    symbol = symbol.strip().upper()

    trades = search_trades(symbol)

    profits = [
        trade["profit_loss"]
        for trade in trades
    ]

    statistics = calculate_statistics(profits)

    return {
        "symbol": symbol,
        **serialize_statistics(statistics),
    }


# Position size calculator endpoint

@app.post(
    "/calculator/position-size",
    tags=["Calculator"],
)
def position_size_calculator(
    data: PositionSizeRequest,
) -> dict:

    try:

        result = calculate_position_size(
            account_balance=data.account_balance,
            risk_percentage=data.risk_percentage,
            entry=data.entry,
            stop_loss=data.stop_loss,
            take_profit=data.take_profit,
            direction=data.direction,
        )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error