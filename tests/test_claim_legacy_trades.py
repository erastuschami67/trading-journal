from contextlib import closing

import pytest

import database

from claim_legacy_trades import claim_legacy_trades


@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_NAME",
        tmp_path / "test_migration.db",
    )

    database.initialize_database()

    with closing(database.connect()) as conn, conn:

        conn.executemany(
            """
            INSERT INTO users (
                username, email, password_hash
            )
            VALUES (?, ?, ?)
            """,
            [
                ("alice", "alice@example.com", "test_hash"),
                ("bob", "bob@example.com", "test_hash"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO trades (
                symbol, direction, entry,
                stop_loss, take_profit, quantity,
                exit_price, profit_loss, risk_reward,
                user_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "XAUUSD", "buy", 2600,
                    2595, 2620, 2,
                    2620, 40, 4, None,
                ),
                (
                    "ETHUSDT", "buy", 2500,
                    2490, 2530, 1,
                    2530, 30, 3, None,
                ),
                (
                    "BTCUSDT", "buy", 95000,
                    94500, 96500, 0.1,
                    94500, -50, 3, 2,
                ),
            ],
        )


def get_trade_owners():

    with closing(database.connect()) as conn:

        rows = conn.execute(
            """
            SELECT id, user_id
            FROM trades
            ORDER BY id
            """
        ).fetchall()

    return dict(rows)


def test_preview_does_not_modify_trades():

    result = claim_legacy_trades(
        "alice",
        [1, 2],
    )

    assert result == [1, 2]

    assert get_trade_owners() == {
        1: None,
        2: None,
        3: 2,
    }


def test_apply_migration():

    result = claim_legacy_trades(
        "alice",
        [1],
        apply=True,
    )

    assert result == [1]

    assert get_trade_owners() == {
        1: 1,
        2: None,
        3: 2,
    }

    trades = database.get_trades(user_id=1)

    assert len(trades) == 1
    assert trades[0]["symbol"] == "XAUUSD"
    assert trades[0]["profit_loss"] == 40


def test_repeated_migration():

    claim_legacy_trades(
        "alice",
        [1, 2],
        apply=True,
    )

    result = claim_legacy_trades(
        "alice",
        [1, 2],
        apply=True,
    )

    assert result == []

    assert get_trade_owners() == {
        1: 1,
        2: 1,
        3: 2,
    }


def test_reject_other_users_trade():

    with pytest.raises(
        ValueError,
        match="belongs to another user",
    ):

        claim_legacy_trades(
            "alice",
            [1, 3],
            apply=True,
        )

    assert get_trade_owners() == {
        1: None,
        2: None,
        3: 2,
    }


def test_missing_trade():

    with pytest.raises(
        ValueError,
        match="do not exist",
    ):

        claim_legacy_trades(
            "alice",
            [1, 999],
            apply=True,
        )

    assert get_trade_owners() == {
        1: None,
        2: None,
        3: 2,
    }


def test_missing_user():

    with pytest.raises(
        ValueError,
        match="User not found",
    ):

        claim_legacy_trades(
            "unknown",
            [1],
            apply=True,
        )


def test_case_insensitive_username():

    result = claim_legacy_trades(
        " ALICE ",
        [1],
        apply=True,
    )

    assert result == [1]
    assert get_trade_owners()[1] == 1


def test_duplicate_trade_ids():

    result = claim_legacy_trades(
        "alice",
        [2, 1, 2, 1],
        apply=True,
    )

    assert result == [1, 2]

    assert get_trade_owners() == {
        1: 1,
        2: 1,
        3: 2,
    }


@pytest.mark.parametrize(
    "trade_ids",
    [
        [],
        [0],
        [-1],
    ],
)
def test_invalid_trade_ids(trade_ids):

    with pytest.raises(
        ValueError,
        match="Valid trade IDs are required",
    ):

        claim_legacy_trades(
            "alice",
            trade_ids,
            apply=True,
        )