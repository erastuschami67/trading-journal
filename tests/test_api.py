import pytest
import database

from fastapi.testclient import TestClient

from api import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "test_api.db"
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
                "username": "test_user",
                "email": "testuser@example.com",
                "password": "TemporaryDemoPassword123!",
            }
        )

        assert registered.status_code == 201

        login = test_client.post(
            "/auth/login",
            json={
                "username": "test_user",
                "password": "TemporaryDemoPassword123!",
            }
        )

        assert login.status_code == 200

        yield test_client


@pytest.fixture
def sample_trade():

    return {
        "symbol": "XAUUSD",
        "direction": "buy",
        "entry": 2600,
        "stop_loss": 2595,
        "take_profit": 2620,
        "quantity": 2,
        "exit_price": 2620,
    }


def test_health_check(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy"
    }


def test_get_empty_trades(client):

    response = client.get("/trades")

    assert response.status_code == 200

    assert response.json() == []


def test_create_trade(client, sample_trade):

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 201

    data = response.json()

    assert data["symbol"] == "XAUUSD"

    assert data["profit_loss"] == 40

    assert data["risk_reward"] == 4


def test_retrieve_trade(client, sample_trade):

    client.post(
        "/trades",
        json=sample_trade
    )

    trades = client.get("/trades").json()

    trade_id = trades[0]["id"]

    response = client.get(
        f"/trades/{trade_id}"
    )

    assert response.status_code == 200

    assert response.json()["symbol"] == "XAUUSD"


def test_update_trade(client, sample_trade):

    client.post(
        "/trades",
        json=sample_trade
    )

    trades = client.get("/trades").json()

    trade_id = trades[0]["id"]

    sample_trade["exit_price"] = 2630

    response = client.put(
        f"/trades/{trade_id}",
        json=sample_trade
    )

    assert response.status_code == 200

    assert response.json()["profit_loss"] == 60

    updated = client.get(
        f"/trades/{trade_id}"
    ).json()

    assert updated["exit_price"] == 2630


def test_delete_trade(client, sample_trade):

    client.post(
        "/trades",
        json=sample_trade
    )

    trades = client.get("/trades").json()

    trade_id = trades[0]["id"]

    response = client.delete(
        f"/trades/{trade_id}"
    )

    assert response.status_code == 200

    response = client.get(
        f"/trades/{trade_id}"
    )

    assert response.status_code == 404


def test_retrieve_nonexistent_trade(client):

    response = client.get(
        "/trades/99999"
    )

    assert response.status_code == 404

    assert response.json()["detail"] == (
        "Trade not found."
    )


def test_update_nonexistent_trade(
    client,
    sample_trade
):

    response = client.put(
        "/trades/99999",
        json=sample_trade
    )

    assert response.status_code == 404


def test_delete_nonexistent_trade(client):

    response = client.delete(
        "/trades/99999"
    )

    assert response.status_code == 404


def test_invalid_trade_direction(
    client,
    sample_trade
):

    sample_trade["direction"] = "invalid"

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 422


def test_invalid_buy_levels(
    client,
    sample_trade
):

    sample_trade["stop_loss"] = 2610

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 422


def test_invalid_sell_levels(
    client,
    sample_trade
):

    sample_trade["direction"] = "sell"

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 422


def test_empty_symbol(client, sample_trade):

    sample_trade["symbol"] = "   "

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 422


def test_invalid_quantity(client, sample_trade):

    sample_trade["quantity"] = 0

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 422


def test_analytics_summary_empty(client):

    response = client.get(
        "/analytics/summary"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_trades"] == 0

    assert data["winning_trades"] == 0

    assert data["losing_trades"] == 0

    assert data["win_rate"] == 0

    assert data["net_profit"] == 0

    assert data["profit_factor"] == 0


def test_analytics_summary_winning_trade(
    client,
    sample_trade
):

    created = client.post(
        "/trades",
        json=sample_trade
    )

    assert created.status_code == 201

    response = client.get(
        "/analytics/summary"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_trades"] == 1

    assert data["winning_trades"] == 1

    assert data["losing_trades"] == 0

    assert data["win_rate"] == 100

    assert data["gross_profit"] == 40

    assert data["net_profit"] == 40

    assert data["average_win"] == 40

    assert data["expectancy"] == 40

    assert data["profit_factor"] is None


def test_analytics_summary_mixed_trades(
    client,
    sample_trade
):

    trades = [
        {**sample_trade, "exit_price": 2620},
        {**sample_trade, "exit_price": 2595},
        {**sample_trade, "exit_price": 2600},
    ]

    for trade in trades:

        response = client.post(
            "/trades",
            json=trade
        )

        assert response.status_code == 201

    response = client.get(
        "/analytics/summary"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_trades"] == 3

    assert data["winning_trades"] == 1

    assert data["losing_trades"] == 1

    assert data["breakeven_trades"] == 1

    assert data["gross_profit"] == 40

    assert data["gross_loss"] == 10

    assert data["net_profit"] == 30

    assert data["average_win"] == 40

    assert data["average_loss"] == 10

    assert data["profit_factor"] == 4

    assert data["expectancy"] == 10

    assert data["win_rate"] == pytest.approx(100 / 3)


def test_analytics_advanced_empty(client):

    response = client.get(
        "/analytics/advanced"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["equity_curve"] == [0]

    assert data["max_drawdown"] == 0

    assert data["longest_winning_streak"] == 0

    assert data["longest_losing_streak"] == 0


def test_analytics_advanced_mixed_trades(
    client,
    sample_trade
):

    exit_prices = [
        2620,
        2610,
        2595,
        2595,
        2615,
    ]

    for exit_price in exit_prices:

        trade = {
            **sample_trade,
            "exit_price": exit_price
        }

        response = client.post(
            "/trades",
            json=trade
        )

        assert response.status_code == 201

    response = client.get(
        "/analytics/advanced"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["equity_curve"] == [
        0, 40, 60, 50, 40, 70
    ]

    assert data["max_drawdown"] == 20

    assert data["longest_winning_streak"] == 2

    assert data["longest_losing_streak"] == 2


def test_analytics_equity_curve_empty(client):

    response = client.get(
        "/analytics/equity-curve"
    )

    assert response.status_code == 200

    assert response.json() == {
        "equity_curve": [0]
    }


def test_analytics_equity_curve(
    client,
    sample_trade
):

    exit_prices = [
        2620,
        2595,
        2610,
    ]

    for exit_price in exit_prices:

        trade = {
            **sample_trade,
            "exit_price": exit_price
        }

        response = client.post(
            "/trades",
            json=trade
        )

        assert response.status_code == 201

    response = client.get(
        "/analytics/equity-curve"
    )

    assert response.status_code == 200

    assert response.json() == {
        "equity_curve": [0, 40, 30, 50]
    }


def test_analytics_by_symbol(
    client,
    sample_trade
):

    gold_trade = {
        **sample_trade,
        "symbol": "XAUUSD"
    }

    bitcoin_trade = {
        **sample_trade,
        "symbol": "BTCUSD"
    }

    assert client.post(
        "/trades",
        json=gold_trade
    ).status_code == 201

    assert client.post(
        "/trades",
        json=bitcoin_trade
    ).status_code == 201

    response = client.get(
        "/analytics/symbol/XAUUSD"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "XAUUSD"

    assert data["total_trades"] == 1

    assert data["net_profit"] == 40


def test_analytics_symbol_case_insensitive(
    client,
    sample_trade
):

    response = client.post(
        "/trades",
        json=sample_trade
    )

    assert response.status_code == 201

    response = client.get(
        "/analytics/symbol/xauusd"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "XAUUSD"

    assert data["total_trades"] == 1

    assert data["net_profit"] == 40


def test_analytics_nonexistent_symbol(client):

    response = client.get(
        "/analytics/symbol/UNKNOWN"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "UNKNOWN"

    assert data["total_trades"] == 0

    assert data["net_profit"] == 0

def test_api_journal_defaults(client, sample_trade):

    response = client.post(
        "/trades", json=sample_trade
    )

    assert response.status_code == 201

    trade = client.get("/trades").json()[0]

    assert trade["strategy"] is None
    assert trade["timeframe"] is None
    assert trade["trading_session"] is None
    assert trade["setup_tags"] == []
    assert trade["plan_followed"] is None
    assert trade["notes"] is None


def test_api_journal_roundtrip(client, sample_trade):

    journal = {
        "strategy": "Smart Money Concepts",
        "timeframe": "M15",
        "trading_session": "London",
        "setup_tags": ["FVG", "MSS", "Liquidity Sweep"],
        "plan_followed": "yes",
        "notes": "Waited for confirmation.",
    }

    response = client.post(
        "/trades",
        json={**sample_trade, **journal},
    )

    assert response.status_code == 201

    trade = client.get("/trades").json()[0]

    detail = client.get(
        f"/trades/{trade['id']}"
    )

    assert detail.status_code == 200

    for record in (trade, detail.json()):

        for field, value in journal.items():
            assert record[field] == value


def test_api_journal_legacy_update(client, sample_trade):

    response = client.post(
        "/trades",
        json={
            **sample_trade,
            "strategy": "Smart Money Concepts",
            "notes": "Original notes.",
            "setup_tags": ["FVG"],
        },
    )

    assert response.status_code == 201

    trade_id = client.get("/trades").json()[0]["id"]

    response = client.put(
        f"/trades/{trade_id}",
        json={
            **sample_trade,
            "exit_price": 2630,
        },
    )

    assert response.status_code == 200

    trade = client.get(
        f"/trades/{trade_id}"
    ).json()

    assert trade["strategy"] == "Smart Money Concepts"
    assert trade["notes"] == "Original notes."
    assert trade["setup_tags"] == ["FVG"]
    assert trade["profit_loss"] == 60


def test_api_journal_partial_update(client, sample_trade):

    response = client.post(
        "/trades",
        json={
            **sample_trade,
            "strategy": "Smart Money Concepts",
            "timeframe": "M15",
            "notes": "Original notes.",
            "setup_tags": ["FVG", "MSS"],
        },
    )

    assert response.status_code == 201

    trade_id = client.get("/trades").json()[0]["id"]

    response = client.put(
        f"/trades/{trade_id}",
        json={
            **sample_trade,
            "timeframe": " M5 ",
            "notes": None,
            "setup_tags": [],
            "plan_followed": "partial",
        },
    )

    assert response.status_code == 200

    trade = client.get(
        f"/trades/{trade_id}"
    ).json()

    assert trade["strategy"] == "Smart Money Concepts"
    assert trade["timeframe"] == "M5"
    assert trade["notes"] is None
    assert trade["setup_tags"] == []
    assert trade["plan_followed"] == "partial"


def test_api_invalid_journal_update(client, sample_trade):

    created = client.post(
        "/trades",
        json={
            **sample_trade,
            "notes": "Original notes.",
        },
    )

    assert created.status_code == 201

    trade_id = client.get("/trades").json()[0]["id"]

    response = client.put(
        f"/trades/{trade_id}",
        json={
            **sample_trade,
            "notes": "Changed notes.",
            "plan_followed": "invalid",
        },
    )

    assert response.status_code == 422

    trade = client.get(
        f"/trades/{trade_id}"
    ).json()

    assert trade["notes"] == "Original notes."


def test_api_journal_account_isolation(client, sample_trade):

    response = client.post(
        "/trades",
        json={
            **sample_trade,
            "notes": "Private journal notes.",
        },
    )

    assert response.status_code == 201

    trade_id = client.get("/trades").json()[0]["id"]

    assert client.post("/auth/logout").status_code == 204

    registered = client.post(
        "/auth/register",
        json={
            "username": "other_journal_user",
            "email": "other_journal@example.com",
            "password": "TemporaryDemoPassword123!",
        },
    )

    assert registered.status_code == 201

    login = client.post(
        "/auth/login",
        json={
            "username": "other_journal_user",
            "password": "TemporaryDemoPassword123!",
        },
    )

    assert login.status_code == 200

    assert client.get("/trades").json() == []

    assert client.get(
        f"/trades/{trade_id}"
    ).status_code == 404

    response = client.put(
        f"/trades/{trade_id}",
        json={
            **sample_trade,
            "notes": "Unauthorized change.",
        },
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "journal",
    [
        {"strategy": "a" * 121},
        {"strategy": 123},
        {"timeframe": "a" * 33},
        {"trading_session": "a" * 41},
        {"notes": "a" * 4001},
        {"setup_tags": None},
        {"setup_tags": "FVG"},
        {"setup_tags": [" "]},
        {"setup_tags": ["a" * 41]},
        {"setup_tags": ["FVG"] * 21},
        {"plan_followed": "invalid"},
        {"user_id": 999},
        {"notes": "invalid\x00text"},
        {"setup_tags": ["invalid\x00tag"]},
    ],
)
def test_api_invalid_journal_metadata(
    client,
    sample_trade,
    journal,
):

    response = client.post(
        "/trades",
        json={**sample_trade, **journal},
    )

    assert response.status_code == 422

    assert client.get("/trades").json() == []
