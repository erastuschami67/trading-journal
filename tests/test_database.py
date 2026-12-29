from contextlib import closing
import sqlite3
import pytest
import database


@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "test_journal.db"
    )
    database.initialize_database()


@pytest.fixture
def sample_trade():
    with closing(database.connect()) as conn, conn:
        cursor = conn.execute(
            """
            INSERT INTO trades (
                symbol, direction, entry,
                stop_loss, take_profit, quantity,
                exit_price, profit_loss, risk_reward
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("XAUUSD", "buy", 2600, 2595,
             2620, 2, 2620, 40, 4)
        )
        return cursor.lastrowid


def test_empty_database():
    assert len(database.get_trades()) == 0


def test_get_trades(sample_trade):
    trades = database.get_trades()

    assert len(trades) == 1
    assert trades[0]["symbol"] == "XAUUSD"


def test_get_trade_profits(sample_trade):
    assert database.get_trade_profits() == [40.0]


def test_search_trades(sample_trade):
    results = database.search_trades("XAUUSD")

    assert len(results) == 1
    assert results[0]["symbol"] == "XAUUSD"


def test_update_trade(sample_trade):
    result = database.update_trade(
        sample_trade,
        "ETHUSDT",
        "buy",
        2600,
        2595,
        2615,
        1,
        2615,
        15,
        3
    )

    assert result is True
    assert database.get_trade_profits() == [15.0]


def test_delete_trade(sample_trade):
    assert database.delete_trade(sample_trade) is True
    assert len(database.get_trades()) == 0
    assert database.delete_trade(sample_trade) is False