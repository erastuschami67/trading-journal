import sqlite3
from contextlib import closing

import database
import pytest


JOURNAL_COLUMNS = {
    "strategy",
    "timeframe",
    "trading_session",
    "setup_tags",
    "plan_followed",
    "notes",
}


@pytest.fixture
def journal_database(tmp_path, monkeypatch):
    monkeypatch.delenv(
        "TRADING_JOURNAL_DATABASE_URL",
        raising=False,
    )

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "journal_test.db",
    )

    return database.DATABASE_NAME


def test_new_database_contains_journal_columns(journal_database):
    database.initialize_database()

    with closing(database.connect()) as connection:
        columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(trades)"
            ).fetchall()
        }

    assert JOURNAL_COLUMNS.issubset(columns)


def test_existing_trade_survives_journal_migration(journal_database):

    with closing(sqlite3.connect(journal_database)) as connection, connection:

        connection.execute("""
            CREATE TABLE trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                direction TEXT NOT NULL,
                entry REAL NOT NULL,
                stop_loss REAL NOT NULL,
                take_profit REAL NOT NULL,
                quantity REAL NOT NULL,
                exit_price REAL NOT NULL,
                profit_loss REAL NOT NULL,
                risk_reward REAL NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            INSERT INTO trades (
                symbol,
                direction,
                entry,
                stop_loss,
                take_profit,
                quantity,
                exit_price,
                profit_loss,
                risk_reward
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "XAUUSD",
            "buy",
            2600,
            2590,
            2620,
            2,
            2620,
            40,
            2,
        ))

    # Verify that repeated migrations are safe.
    database.initialize_database()
    database.initialize_database()

    with closing(database.connect()) as connection:

        connection.row_factory = sqlite3.Row

        trade = connection.execute(
            "SELECT * FROM trades"
        ).fetchone()

        assert trade["symbol"] == "XAUUSD"
        assert trade["profit_loss"] == 40

        assert trade["strategy"] is None
        assert trade["timeframe"] is None
        assert trade["trading_session"] is None
        assert trade["setup_tags"] == "[]"
        assert trade["plan_followed"] is None
        assert trade["notes"] is None