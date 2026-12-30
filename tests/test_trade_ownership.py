import sqlite3
import pytest

from contextlib import closing

import database

from trade import Trade


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "ownership_test.db"
    )

    database.initialize_database()


def create_test_user(username):

    with closing(database.connect()) as conn, conn:

        cursor = conn.execute("""
            INSERT INTO users (
                username,
                email,
                password_hash
            )
            VALUES (?, ?, ?)
        """, (
            username,
            f"{username}@example.com",
            "test-placeholder-hash"
        ))

        return cursor.lastrowid


@pytest.fixture
def accounts(isolated_db):

    first_user = create_test_user("alice")

    second_user = create_test_user("bob")

    return first_user, second_user


@pytest.fixture
def sample_trade():

    return Trade(
        symbol="XAUUSD",
        direction="buy",
        entry=2600,
        stop_loss=2595,
        take_profit=2620,
        quantity=2
    )


def test_foreign_keys_enabled(isolated_db):

    with closing(database.connect()) as conn:

        result = conn.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

        assert result[0] == 1


def test_user_trade_isolation(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620,
        user_id=alice
    )

    database.save_trade(
        sample_trade,
        2595,
        user_id=bob
    )

    alice_trades = database.get_trades(alice)

    bob_trades = database.get_trades(bob)

    assert len(alice_trades) == 1

    assert len(bob_trades) == 1

    assert alice_trades[0]["profit_loss"] == 40

    assert bob_trades[0]["profit_loss"] == -10

    assert database.get_trades() == []


def test_analytics_isolation(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620,
        user_id=alice
    )

    database.save_trade(
        sample_trade,
        2595,
        user_id=bob
    )

    assert database.get_trade_profits(alice) == [40]

    assert database.get_trade_profits(bob) == [-10]


def test_search_isolation(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620,
        user_id=alice
    )

    assert len(
        database.search_trades("XAUUSD", alice)
    ) == 1

    assert database.search_trades(
        "XAUUSD",
        bob
    ) == []


def test_cross_user_trade_access_denied(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620,
        user_id=alice
    )

    trade_id = database.get_trades(alice)[0]["id"]

    assert database.get_trade_by_id(
        trade_id,
        alice
    ) is not None

    assert database.get_trade_by_id(
        trade_id,
        bob
    ) is None


def test_cross_user_update_denied(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620,
        user_id=alice
    )

    trade_id = database.get_trades(alice)[0]["id"]

    updated = database.update_trade(
        trade_id,
        "ETHUSDT",
        "buy",
        2600,
        2595,
        2620,
        2,
        2620,
        40,
        4,
        user_id=bob
    )

    assert updated is False

    assert database.get_trade_by_id(
        trade_id,
        alice
    )["symbol"] == "XAUUSD"


def test_cross_user_delete_denied(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620,
        user_id=alice
    )

    trade_id = database.get_trades(alice)[0]["id"]

    assert database.delete_trade(
        trade_id,
        user_id=bob
    ) is False

    assert len(database.get_trades(alice)) == 1

    assert database.delete_trade(
        trade_id,
        user_id=alice
    ) is True


def test_invalid_trade_owner(
    isolated_db,
    sample_trade
):

    with pytest.raises(sqlite3.IntegrityError):

        database.save_trade(
            sample_trade,
            2620,
            user_id=99999
        )


def test_legacy_trade_preservation(
    accounts,
    sample_trade
):

    alice, bob = accounts

    database.save_trade(
        sample_trade,
        2620
    )

    database.initialize_database()

    assert len(database.get_trades()) == 1

    assert database.get_trades(alice) == []

    assert database.get_trades(bob) == []


def test_database_migration(tmp_path, monkeypatch):

    old_database = tmp_path / "legacy.db"

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        old_database
    )

    with closing(sqlite3.connect(old_database)) as conn, conn:

        conn.execute("""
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

        conn.execute("""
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
            VALUES (
                'XAUUSD',
                'buy',
                2600,
                2595,
                2620,
                2,
                2620,
                40,
                4
            )
        """)

    database.initialize_database()

    database.initialize_database()

    trades = database.get_trades()

    assert len(trades) == 1

    assert trades[0]["symbol"] == "XAUUSD"

    assert trades[0]["profit_loss"] == 40

    with closing(database.connect()) as conn:

        owner = conn.execute(
            "SELECT user_id FROM trades"
        ).fetchone()

        assert owner[0] is None