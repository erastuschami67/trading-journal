import json
import database
import os
from uuid import uuid4

import pytest

from psycopg.conninfo import conninfo_to_dict

import postgres_trades

from postgres_database import connect_postgres
from postgres_schema import initialize_postgres_schema
from trade import Trade


# Isolated PostgreSQL test environment

@pytest.fixture
def postgres_users(monkeypatch):

    url = os.getenv(
        "TRADING_JOURNAL_TEST_POSTGRES_URL",
        ""
    ).strip()

    if not url:

        pytest.skip(
            "Local PostgreSQL test URL is not configured."
        )

    parameters = conninfo_to_dict(url)

    # Never run these tests against a cloud database.

    if (
        parameters.get("host")
        not in ("localhost", "127.0.0.1", "::1")
        or parameters.get("hostaddr")
        or parameters.get("dbname") != "journal_test"
        or parameters.get("sslmode") != "disable"
    ):

        pytest.fail(
            "PostgreSQL tests require a dedicated "
            "local journal_test database."
        )

    monkeypatch.setenv(
        "TRADING_JOURNAL_DATABASE_URL",
        url
    )

    monkeypatch.setenv(
        "TRADING_JOURNAL_ENV",
        "development"
    )

    with connect_postgres() as connection:

        actual_database = connection.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        assert actual_database == "journal_test"

    initialize_postgres_schema()

    unique_id = uuid4().hex[:16]

    with connect_postgres() as connection:

        first_user = connection.execute("""
            INSERT INTO users (
                username,
                email,
                password_hash
            )
            VALUES (%s, %s, %s)
            RETURNING id
        """, (
            f"test_a_{unique_id}",
            f"test_a_{unique_id}@example.com",
            "test-only-placeholder",
        )).fetchone()[0]

        second_user = connection.execute("""
            INSERT INTO users (
                username,
                email,
                password_hash
            )
            VALUES (%s, %s, %s)
            RETURNING id
        """, (
            f"test_b_{unique_id}",
            f"test_b_{unique_id}@example.com",
            "test-only-placeholder",
        )).fetchone()[0]

    try:

        yield first_user, second_user

    finally:

        # Remove only records created by this fixture.

        with connect_postgres() as connection:

            connection.execute("""
                DELETE FROM trades
                WHERE user_id IN (%s, %s)
            """, (
                first_user,
                second_user,
            ))

            connection.execute("""
                DELETE FROM users
                WHERE id IN (%s, %s)
            """, (
                first_user,
                second_user,
            ))


# Create a sample trade

def sample_trade():

    return Trade(
        symbol="XAUUSD",
        direction="buy",
        entry=2600,
        stop_loss=2595,
        take_profit=2620,
        quantity=2,
    )


# Save and retrieve a trade

def test_save_and_get_trades(postgres_users):

    user_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        user_id
    )

    trades = postgres_trades.get_trades(user_id)

    assert len(trades) == 1
    assert trades[0]["symbol"] == "XAUUSD"
    assert trades[0]["quantity"] == 2
    assert trades[0]["profit_loss"] == pytest.approx(40)
    assert trades[0]["risk_reward"] == pytest.approx(4)


# Retrieve an empty trade history

def test_empty_trade_history(postgres_users):

    user_id, _ = postgres_users

    assert postgres_trades.get_trades(user_id) == []
    assert postgres_trades.get_trade_profits(user_id) == []


# Retrieve a specific trade

def test_get_trade_by_id(postgres_users):

    user_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        user_id
    )

    trade_id = postgres_trades.get_trades(
        user_id
    )[0]["id"]

    trade = postgres_trades.get_trade_by_id(
        trade_id,
        user_id
    )

    assert trade is not None
    assert trade["id"] == trade_id
    assert trade["symbol"] == "XAUUSD"


# Search using case-insensitive symbols

def test_search_trades(postgres_users):

    user_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        user_id
    )

    results = postgres_trades.search_trades(
        "  xauusd  ",
        user_id
    )

    assert len(results) == 1
    assert results[0]["symbol"] == "XAUUSD"

    assert postgres_trades.search_trades(
        "BTCUSDT",
        user_id
    ) == []


# Update a trade

def test_update_trade(postgres_users):

    user_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        user_id
    )

    trade_id = postgres_trades.get_trades(
        user_id
    )[0]["id"]

    updated = postgres_trades.update_trade(
        trade_id=trade_id,
        symbol="XAUUSD",
        direction="buy",
        entry=2600,
        stop_loss=2595,
        take_profit=2620,
        quantity=2,
        exit_price=2625,
        profit_loss=50,
        risk_reward=4,
        user_id=user_id,
    )

    assert updated is True

    trade = postgres_trades.get_trade_by_id(
        trade_id,
        user_id
    )

    assert trade["exit_price"] == pytest.approx(2625)
    assert trade["profit_loss"] == pytest.approx(50)


# Delete a trade

def test_delete_trade(postgres_users):

    user_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        user_id
    )

    trade_id = postgres_trades.get_trades(
        user_id
    )[0]["id"]

    assert postgres_trades.delete_trade(
        trade_id,
        user_id
    ) is True

    assert postgres_trades.get_trades(user_id) == []

    assert postgres_trades.delete_trade(
        trade_id,
        user_id
    ) is False


# Retrieve chronological trading profits

def test_get_trade_profits(postgres_users):

    user_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        user_id
    )

    losing_trade = Trade(
        symbol="XAUUSD",
        direction="sell",
        entry=2600,
        stop_loss=2605,
        take_profit=2580,
        quantity=2,
    )

    postgres_trades.save_trade(
        losing_trade,
        2605,
        user_id
    )

    profits = postgres_trades.get_trade_profits(
        user_id
    )

    assert profits == pytest.approx([40, -10])


# Prevent cross-account reads

def test_trade_read_isolation(postgres_users):

    owner_id, other_user_id = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        owner_id
    )

    trade_id = postgres_trades.get_trades(
        owner_id
    )[0]["id"]

    assert postgres_trades.get_trades(
        other_user_id
    ) == []

    assert postgres_trades.get_trade_by_id(
        trade_id,
        other_user_id
    ) is None

    assert postgres_trades.get_trade_profits(
        other_user_id
    ) == []

    assert postgres_trades.search_trades(
        "XAUUSD",
        other_user_id
    ) == []


# Prevent cross-account updates and deletions

def test_trade_mutation_isolation(postgres_users):

    owner_id, other_user_id = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        owner_id
    )

    trade_id = postgres_trades.get_trades(
        owner_id
    )[0]["id"]

    updated = postgres_trades.update_trade(
        trade_id=trade_id,
        symbol="BTCUSDT",
        direction="buy",
        entry=100,
        stop_loss=90,
        take_profit=120,
        quantity=1,
        exit_price=120,
        profit_loss=20,
        risk_reward=2,
        user_id=other_user_id,
    )

    assert updated is False

    assert postgres_trades.delete_trade(
        trade_id,
        other_user_id
    ) is False

    original = postgres_trades.get_trade_by_id(
        trade_id,
        owner_id
    )

    assert original["symbol"] == "XAUUSD"


# Prevent anonymous access to owned trades

def test_unowned_trade_isolation(postgres_users):

    owner_id, _ = postgres_users

    postgres_trades.save_trade(
        sample_trade(),
        2620,
        owner_id
    )

    trade_id = postgres_trades.get_trades(
        owner_id
    )[0]["id"]

    assert postgres_trades.get_trade_by_id(
        trade_id,
        None
    ) is None

    assert postgres_trades.delete_trade(
        trade_id,
        None
    ) is False


@pytest.fixture
def journal_accounts(postgres_users):

    return postgres_users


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
