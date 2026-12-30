import csv
import io

import pytest

from fastapi.testclient import TestClient

import api

from exporter import EXPORT_FIELDS


@pytest.fixture
def sample_trades():

    return [
        {
            "id": 1,
            "symbol": "XAUUSD",
            "direction": "buy",
            "entry": 2500,
            "profit_loss": 30,
        },
        {
            "id": 2,
            "symbol": "BTCUSDT",
            "direction": "sell",
            "entry": 95000,
            "profit_loss": -50,
        },
        {
            "id": 3,
            "symbol": "ETHUSDT",
            "direction": "buy",
            "entry": 2500,
            "profit_loss": 60,
        },
    ]


@pytest.fixture
def client(monkeypatch, sample_trades):

    monkeypatch.setattr(
        api,
        "initialize_database",
        lambda: None,
    )

    monkeypatch.setattr(
        api,
        "get_trades",
        lambda: sample_trades,
    )

    with TestClient(api.app) as test_client:

        yield test_client


def read_csv_response(response):

    text = response.content.decode("utf-8-sig")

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

    assert rows[0]["symbol"] == "XAUUSD"

    assert rows[1]["profit_loss"] == "-50"


def test_export_selected_trades(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [3, 1],
        },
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
        },
    )

    assert response.status_code == 200

    rows = read_csv_response(response)

    assert len(rows) == 2

    assert [
        row["id"] for row in rows
    ] == ["1", "3"]


def test_export_empty_selection(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [],
        },
    )

    assert response.status_code == 200

    assert read_csv_response(response) == []

    reader = csv.DictReader(
        io.StringIO(
            response.content.decode("utf-8-sig")
        )
    )

    assert reader.fieldnames == EXPORT_FIELDS


def test_export_empty_database(client, monkeypatch):

    monkeypatch.setattr(
        api,
        "get_trades",
        lambda: [],
    )

    response = client.get("/trades/export")

    assert response.status_code == 200

    assert read_csv_response(response) == []


def test_export_missing_trade(client):

    response = client.post(
        "/trades/export",
        json={
            "trade_ids": [1, 999],
        },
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
def test_invalid_export_request(client, payload):

    response = client.post(
        "/trades/export",
        json=payload,
    )

    assert response.status_code == 422


def test_export_cors_headers(client):

    response = client.get(
        "/trades/export",
        headers={
            "Origin": "http://localhost:5173",
        },
    )

    assert response.status_code == 200

    assert response.headers[
        "access-control-allow-origin"
    ] == "http://localhost:5173"

    assert "content-disposition" in (
        response.headers[
            "access-control-expose-headers"
        ].lower()
    )