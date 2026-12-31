import pytest
import database

from fastapi.testclient import TestClient

from api import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "calculator_api_test.db"
    )

    with TestClient(
        create_app()
    ) as test_client:

        yield test_client


def valid_payload():

    return {
        "account_balance": 1000,
        "risk_percentage": 1,
        "entry": 2500,
        "stop_loss": 2490,
        "take_profit": 2530,
        "direction": "buy",
    }


def test_buy_position_calculator(client):

    response = client.post(
        "/calculator/position-size",
        json=valid_payload(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["risk_amount"] == pytest.approx(10)

    assert data["position_size"] == pytest.approx(1)

    assert data["potential_profit"] == pytest.approx(30)

    assert data["potential_loss"] == pytest.approx(10)

    assert data["risk_reward"] == pytest.approx(3)


def test_sell_position_calculator(client):

    payload = valid_payload()

    payload.update({
        "direction": "sell",
        "stop_loss": 2510,
        "take_profit": 2470,
    })

    response = client.post(
        "/calculator/position-size",
        json=payload,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["direction"] == "sell"

    assert data["position_size"] == pytest.approx(1)

    assert data["potential_profit"] == pytest.approx(30)

    assert data["potential_loss"] == pytest.approx(10)


@pytest.mark.parametrize(
    "field,value",
    [
        ("account_balance", -1000),
        ("risk_percentage", 0),
        ("risk_percentage", 101),
        ("entry", 0),
        ("stop_loss", 2500),
        ("stop_loss", 2510),
        ("take_profit", 2400),
        ("direction", "invalid"),
    ],
)
def test_invalid_calculator_request(
    client,
    field,
    value
):

    payload = valid_payload()

    payload[field] = value

    response = client.post(
        "/calculator/position-size",
        json=payload,
    )

    assert response.status_code == 422


def test_missing_calculator_field(client):

    payload = valid_payload()

    del payload["account_balance"]

    response = client.post(
        "/calculator/position-size",
        json=payload,
    )

    assert response.status_code == 422