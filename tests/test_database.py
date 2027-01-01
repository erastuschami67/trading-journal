import json
from trade import Trade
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


@pytest.fixture
def journal_accounts():

    with closing(database.connect()) as conn, conn:

        owner = conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash
            )
            VALUES (?, ?, ?)
            """,
            ("journal_owner", "owner@example.com", "test-only"),
        ).lastrowid

        other = conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash
            )
            VALUES (?, ?, ?)
            """,
            ("other_user", "other@example.com", "test-only"),
        ).lastrowid

    return owner, other


def create_journal_trade(owner_id, journal=None):

    trade = Trade(
        symbol="XAUUSD",
        direction="buy",
        entry=2600,
        stop_loss=2595,
        take_profit=2620,
        quantity=2,
    )

    database.save_trade(
        trade,
        2620,
        user_id=owner_id,
        journal=journal,
    )

    return database.get_trades(owner_id)[0]["id"]


def edit_journal_trade(trade_id, owner_id, **kwargs):

    return database.update_trade(
        trade_id,
        "XAUUSD",
        "buy",
        2600,
        2595,
        2620,
        2,
        2625,
        50,
        4,
        user_id=owner_id,
        **kwargs,
    )


def test_journal_default_values(journal_accounts):

    owner_id, _ = journal_accounts

    trade_id = create_journal_trade(owner_id)

    trade = database.get_trade_by_id(
        trade_id, owner_id
    )

    assert trade["strategy"] is None
    assert trade["timeframe"] is None
    assert trade["trading_session"] is None
    assert trade["plan_followed"] is None
    assert trade["notes"] is None
    assert json.loads(trade["setup_tags"]) == []


def test_journal_metadata_persistence(journal_accounts):

    owner_id, _ = journal_accounts

    journal = {
        "strategy": "Smart Money Concepts",
        "timeframe": "M15",
        "trading_session": "London",
        "setup_tags": ["FVG", "MSS", "Liquidity Sweep"],
        "plan_followed": "yes",
        "notes": "Waited for confirmation.",
    }

    trade_id = create_journal_trade(
        owner_id, journal
    )

    records = [
        database.get_trade_by_id(trade_id, owner_id),
        database.get_trades(owner_id)[0],
        database.search_trades("XAUUSD", owner_id)[0],
    ]

    for trade in records:

        for field, value in journal.items():

            if field == "setup_tags":
                assert json.loads(trade[field]) == value
            else:
                assert trade[field] == value

    assert records[0]["profit_loss"] == pytest.approx(40)


def test_journal_partial_updates(journal_accounts):

    owner_id, _ = journal_accounts

    trade_id = create_journal_trade(
        owner_id,
        {
            "strategy": "Smart Money Concepts",
            "timeframe": "M15",
            "setup_tags": ["FVG"],
            "notes": "Original notes.",
        },
    )

    assert edit_journal_trade(
        trade_id,
        owner_id,
    ) is True

    assert edit_journal_trade(
        trade_id,
        owner_id,
        journal={"timeframe": "M5"},
    ) is True

    trade = database.get_trade_by_id(
        trade_id, owner_id
    )

    assert trade["strategy"] == "Smart Money Concepts"
    assert trade["timeframe"] == "M5"
    assert trade["notes"] == "Original notes."
    assert json.loads(trade["setup_tags"]) == ["FVG"]

    assert edit_journal_trade(
        trade_id,
        owner_id,
        journal={
            "notes": None,
            "setup_tags": [],
        },
    ) is True

    trade = database.get_trade_by_id(
        trade_id, owner_id
    )

    assert trade["notes"] is None
    assert json.loads(trade["setup_tags"]) == []
    assert trade["strategy"] == "Smart Money Concepts"


def test_journal_account_isolation(journal_accounts):

    owner_id, other_user_id = journal_accounts

    trade_id = create_journal_trade(
        owner_id,
        {"notes": "Private journal notes."},
    )

    assert database.get_trade_by_id(
        trade_id, other_user_id
    ) is None

    assert database.get_trades(other_user_id) == []

    assert database.search_trades(
        "XAUUSD", other_user_id
    ) == []

    assert edit_journal_trade(
        trade_id,
        other_user_id,
        journal={"notes": "Unauthorized change."},
    ) is False

    original = database.get_trade_by_id(
        trade_id, owner_id
    )

    assert original["notes"] == "Private journal notes."


def test_invalid_journal_update_is_atomic(journal_accounts):

    owner_id, _ = journal_accounts

    trade_id = create_journal_trade(
        owner_id,
        {"notes": "Original notes."},
    )

    with pytest.raises(ValueError):

        edit_journal_trade(
            trade_id,
            owner_id,
            journal={
                "notes": "Changed notes.",
                "plan_followed": "invalid",
            },
        )

    trade = database.get_trade_by_id(
        trade_id, owner_id
    )

    assert trade["notes"] == "Original notes."
    assert trade["profit_loss"] == pytest.approx(40)
