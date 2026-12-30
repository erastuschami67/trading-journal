import csv
import io

import pytest

from fastapi.testclient import TestClient

import database

from api import create_app
from exporter import EXPORT_FIELDS


@pytest.fixture
def sample_trades():

    return [
        {
            "symbol": "XAUUSD",
            "direction": "buy",
            "entry": 2500,
            "stop_loss": 2490,
            "take_profit": 2530,
            "quantity": 1,
            "exit_price": 2530,
        },
        {
            "symbol": "BTCUSDT",
            "direction": "sell",
            "entry": 95000,
            "stop_loss": 95500,
            "take_profit": 93500,
            "quantity": 0.1,
            "exit_price": 95500,
        },
        {
            "symbol": "ETHUSDT",
            "direction": "buy",
            "entry": 2500,
            "stop_loss": 2490,
            "take_profit": 2560,
            "quantity": 1,
            "exit_price": 2560,
        },
    ]


@pytest.fixture
def client(
    tmp_path,
    monkeypatch,
    sample_trades
):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "export_api_test.db"
    )

    monkeypatch.delenv(
        "TRADING_JOURNAL_LOCAL_DEV",
        raising=False
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ORIGIN",
        "https://testserver"
    )

    with TestClient(
        create_app(),
        base_url="https://testserver",
        headers={
            "Origin": "https://testserver",
            "X-CSRF-Protection": "1",
        }
    ) as test_client:

        registered = test_client.post(
            "/auth/register",
            json={
                "username": "export_user",
                "email": "exportuser@example.com",
                "password": "TemporaryDemoPassword123!",
            }
        )

        assert registered.status_code == 201

        login = test_client.post(
            "/auth/login",
            json={
                "username": "export_user",
                "password": "TemporaryDemoPassword123!",
            }
        )

        assert login.status_code == 200

        for trade in sample_trades:

            response = test_client.post(
                "/trades",
                json=trade
            )

            assert response.status_code == 201

        yield test_client


def read_csv_response(response):

    text = response.content.decode(
        "utf-8-sig"
    )

    return list(
        csv.DictReader(io.StringIO(text))
    )


def test_export_all_trades(client):

    response = client.get("/trades/export")

    assert response.status_code == 200

    assert response.headers[
        "content-type"
    ].startswith("text/csv")

    assert response.headers[
        "content-disposition"
    ] == 'attachment; filename="trades_export.csv"'

    assert response.content.startswith(
        b"\xef\xbb\xbf"
    )

    rows = read_csv_response(response)

    assert len(rows) == 3

    assert [
        row["symbol"]
        for row in rows
    ] == [
        "ETHUSDT",
        "BTCUSDT",
        "XAUUSD",
    ]

    assert float(
        rows[1]["profit_loss"]
    ) == -50


def test_export_selected_trades(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [3, 1],
        }
    )

    assert response.status_code == 200

    assert response.headers[
        "content-disposition"
    ] == (
        'attachment; filename="filtered_trades_export.csv"'
    )

    rows = read_csv_response(response)

    assert len(rows) == 2

    assert rows[0]["symbol"] == "ETHUSDT"

    assert rows[1]["symbol"] == "XAUUSD"


def test_export_duplicate_ids(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [1, 1, 3],
        }
    )

    assert response.status_code == 200

    rows = read_csv_response(response)

    assert len(rows) == 2

    assert [
        row["id"]
        for row in rows
    ] == ["1", "3"]


def test_export_empty_selection(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [],
        }
    )

    assert response.status_code == 200

    assert read_csv_response(response) == []

    reader = csv.DictReader(
        io.StringIO(
            response.content.decode(
                "utf-8-sig"
            )
        )
    )

    assert reader.fieldnames == EXPORT_FIELDS


def test_export_empty_database(client):

    response = client.get("/trades")

    assert response.status_code == 200

    for trade in response.json():

        deleted = client.delete(
            f"/trades/{trade['id']}"
        )

        assert deleted.status_code == 200

    response = client.get("/trades/export")

    assert response.status_code == 200

    assert read_csv_response(response) == []


def test_export_missing_trade(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [1, 999],
        }
    )

    assert response.status_code == 409

    assert "no longer exist" in (
        response.json()["detail"]
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"trade_ids": [0]},
        {"trade_ids": [-1]},
        {"trade_ids": ["1"]},
        {"trade_ids": [True]},
        {"trade_ids": [1.1]},
        {"trade_ids": "1"},
        {},
    ],
)
def test_invalid_export_request(
    client,
    payload
):

    response = client.post(
        "/trades/export",
        json=payload
    )

    assert response.status_code == 422


def test_export_cors_headers(client):

    response = client.get(
        "/trades/export",
        headers={
            "Origin": "https://testserver",
        }
    )

    assert response.status_code == 200

    assert response.headers[
        "access-control-allow-origin"
    ] == "https://testserver"

    assert response.headers[
        "access-control-allow-credentials"
    ] == "true"

    assert "content-disposition" in (
        response.headers[
            "access-control-expose-headers"
        ].lower()
    )