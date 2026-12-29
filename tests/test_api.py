
import pytest
import database

from fastapi.testclient import TestClient
from api import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "test_api.db"
    )

    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_get_empty_trades(client):
    response = client.get("/trades")

    assert response.status_code == 200
    assert response.json() == []

@pytest.fixture
def sample_trade():
    return {
        "symbol": "XAUUSD",
        "direction": "buy",
        "entry": 2600,
        "stop_loss": 2595,
        "take_profit": 2620,
        "quantity": 2,
        "exit_price": 2620
    }


def test_create_trade(client, sample_trade):
    response = client.post("/trades", json=sample_trade)

    assert response.status_code == 201

    data = response.json()

    assert data["symbol"] == "XAUUSD"
    assert data["profit_loss"] == 40
    assert data["risk_reward"] == 4


def test_retrieve_trade(client, sample_trade):
    client.post("/trades", json=sample_trade)

    trades = client.get("/trades").json()
    trade_id = trades[0]["id"]

    response = client.get(f"/trades/{trade_id}")

    assert response.status_code == 200
    assert response.json()["symbol"] == "XAUUSD"


def test_update_trade(client, sample_trade):
    client.post("/trades", json=sample_trade)

    trades = client.get("/trades").json()
    trade_id = trades[0]["id"]

    sample_trade["exit_price"] = 2630

    response = client.put(
        f"/trades/{trade_id}",
        json=sample_trade
    )

    assert response.status_code == 200
    assert response.json()["profit_loss"] == 60

    updated = client.get(f"/trades/{trade_id}").json()
    assert updated["exit_price"] == 2630


def test_delete_trade(client, sample_trade):
    client.post("/trades", json=sample_trade)

    trades = client.get("/trades").json()
    trade_id = trades[0]["id"]

    response = client.delete(f"/trades/{trade_id}")

    assert response.status_code == 200

    response = client.get(f"/trades/{trade_id}")

    assert response.status_code == 404

def test_retrieve_nonexistent_trade(client):
    response = client.get("/trades/99999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Trade not found."


def test_update_nonexistent_trade(client, sample_trade):
    response = client.put(
        "/trades/99999",
        json=sample_trade
    )

    assert response.status_code == 404


def test_delete_nonexistent_trade(client):
    response = client.delete("/trades/99999")

    assert response.status_code == 404


def test_invalid_trade_direction(client, sample_trade):
    sample_trade["direction"] = "invalid"

    response = client.post("/trades", json=sample_trade)

    assert response.status_code == 422


def test_invalid_buy_levels(client, sample_trade):
    sample_trade["stop_loss"] = 2610

    response = client.post("/trades", json=sample_trade)

    assert response.status_code == 422


def test_invalid_sell_levels(client, sample_trade):
    sample_trade["direction"] = "sell"

    response = client.post("/trades", json=sample_trade)

    assert response.status_code == 422


def test_empty_symbol(client, sample_trade):
    sample_trade["symbol"] = "   "

    response = client.post("/trades", json=sample_trade)

    assert response.status_code == 422


def test_invalid_quantity(client, sample_trade):
    sample_trade["quantity"] = 0

    response = client.post("/trades", json=sample_trade)

    assert response.status_code == 422
