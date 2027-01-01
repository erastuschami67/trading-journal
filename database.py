import os
import sqlite3

from pathlib import Path
from contextlib import closing

import postgres_database
import postgres_schema
import postgres_trades
from trade import encode_journal_fields


DATABASE_NAME = Path(
    os.getenv(
        "TRADING_JOURNAL_DATABASE_PATH",
        str(Path(__file__).with_name("trading_journal.db"))
    )
)


TRADE_COLUMNS = """
    id,
    symbol,
    direction,
    entry,
    stop_loss,
    take_profit,
    quantity,
    exit_price,
    profit_loss,
    risk_reward,
    created_at,
    strategy,
    timeframe,
    trading_session,
    setup_tags,
    plan_followed,
    notes
"""


# Database connection

def connect():

    if postgres_database.postgres_enabled():

        raise postgres_database.DatabaseConfigurationError(
            "SQLite connection is unavailable when "
            "PostgreSQL is enabled."
        )

    connection = sqlite3.connect(DATABASE_NAME)

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# Database initialization and migration

def initialize_database():

    if postgres_database.postgres_enabled():

        postgres_schema.initialize_postgres_schema()

        return

    with closing(connect()) as connection, connection:

        connection.execute("BEGIN IMMEDIATE")

        # Create users table

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create trades table

        connection.execute("""
            CREATE TABLE IF NOT EXISTS trades (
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
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER REFERENCES users(id)
            )
        """)

        # Inspect existing trades table

        columns = connection.execute(
            "PRAGMA table_info(trades)"
        ).fetchall()

        column_names = {
            column[1]
            for column in columns
        }

        # Upgrade databases created before authentication

        if "user_id" not in column_names:

            connection.execute("""
                ALTER TABLE trades
                ADD COLUMN user_id INTEGER
                REFERENCES users(id)
            """)

        # Enhanced trade journaling migration

        journal_columns = (
            ("strategy", "TEXT"),
            ("timeframe", "TEXT"),
            ("trading_session", "TEXT"),
            ("setup_tags", "TEXT NOT NULL DEFAULT '[]'"),
            ("plan_followed", "TEXT"),
            ("notes", "TEXT"),
        )

        for name, definition in journal_columns:

            if name not in column_names:

                connection.execute(
                    f"ALTER TABLE trades "
                    f"ADD COLUMN {name} {definition}"
                )

        # Indexes for ownership and analytics queries

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_trades_user_id
            ON trades(user_id, id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_trades_user_created_at
            ON trades(user_id, created_at, id)
        """)


# Save a trade

def save_trade(
    trade,
    exit_price,
    user_id=None,
    *,
    journal=None,
):

    if postgres_database.postgres_enabled():

        return postgres_trades.save_trade(
            trade,
            exit_price,
            user_id,
            **({"journal": journal} if journal is not None else {}),
        )

    fields = encode_journal_fields(journal)
    columns = "".join(f", {name}" for name in fields)
    placeholders = ", ?" * len(fields)

    with closing(connect()) as connection, connection:

        connection.execute(f"""
            INSERT INTO trades (
                symbol,
                direction,
                entry,
                stop_loss,
                take_profit,
                quantity,
                exit_price,
                profit_loss,
                risk_reward,
                user_id{columns}
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?{placeholders})
        """, (
            trade.symbol,
            trade.direction,
            trade.entry,
            trade.stop_loss,
            trade.take_profit,
            trade.quantity,
            exit_price,
            trade.profit_loss(exit_price),
            trade.risk_reward(),
            user_id,
            *fields.values(),
        ))


# Retrieve trade records

def get_trades(user_id=None):

    if postgres_database.postgres_enabled():

        return postgres_trades.get_trades(user_id)

    with closing(connect()) as connection:

        connection.row_factory = sqlite3.Row

        return connection.execute(
            f"""
            SELECT {TRADE_COLUMNS}
            FROM trades
            WHERE user_id IS ?
            ORDER BY id DESC
            """,
            (user_id,)
        ).fetchall()


# Retrieve trade profits

def get_trade_profits(user_id=None):

    if postgres_database.postgres_enabled():

        return postgres_trades.get_trade_profits(user_id)

    with closing(connect()) as connection:

        rows = connection.execute("""
            SELECT profit_loss
            FROM trades
            WHERE user_id IS ?
            ORDER BY created_at ASC, id ASC
        """, (user_id,)).fetchall()

    return [row[0] for row in rows]


# Delete a trade

def delete_trade(
    trade_id,
    user_id=None
):

    if postgres_database.postgres_enabled():

        return postgres_trades.delete_trade(
            trade_id,
            user_id
        )

    with closing(connect()) as connection, connection:

        cursor = connection.execute("""
            DELETE FROM trades
            WHERE id = ?
            AND user_id IS ?
        """, (
            trade_id,
            user_id
        ))

        return cursor.rowcount > 0


# Update a trade

def update_trade(
    trade_id,
    symbol,
    direction,
    entry,
    stop_loss,
    take_profit,
    quantity,
    exit_price,
    profit_loss,
    risk_reward,
    user_id=None,
    *,
    journal=None,
):

    if postgres_database.postgres_enabled():

        return postgres_trades.update_trade(
            trade_id=trade_id,
            symbol=symbol,
            direction=direction,
            entry=entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            quantity=quantity,
            exit_price=exit_price,
            profit_loss=profit_loss,
            risk_reward=risk_reward,
            user_id=user_id,
            **({"journal": journal} if journal is not None else {}),
        )

    fields = encode_journal_fields(journal)
    assignments = "".join(
        f", {name} = ?" for name in fields
    )

    with closing(connect()) as connection, connection:

        cursor = connection.execute(f"""
            UPDATE trades
            SET symbol = ?,
                direction = ?,
                entry = ?,
                stop_loss = ?,
                take_profit = ?,
                quantity = ?,
                exit_price = ?,
                profit_loss = ?,
                risk_reward = ?{assignments}
            WHERE id = ?
            AND user_id IS ?
        """, (
            symbol,
            direction,
            entry,
            stop_loss,
            take_profit,
            quantity,
            exit_price,
            profit_loss,
            risk_reward,
            *fields.values(),
            trade_id,
            user_id
        ))

        return cursor.rowcount > 0


# Search trades by symbol

def search_trades(
    symbol,
    user_id=None
):

    if postgres_database.postgres_enabled():

        return postgres_trades.search_trades(
            symbol,
            user_id
        )

    with closing(connect()) as connection:

        connection.row_factory = sqlite3.Row

        return connection.execute(
            f"""
            SELECT {TRADE_COLUMNS}
            FROM trades
            WHERE UPPER(symbol) = UPPER(?)
            AND user_id IS ?
            ORDER BY id DESC
            """,
            (
                symbol.strip(),
                user_id
            )
        ).fetchall()


# Retrieve a specific trade

def get_trade_by_id(
    trade_id,
    user_id=None
):

    if postgres_database.postgres_enabled():

        return postgres_trades.get_trade_by_id(
            trade_id,
            user_id
        )

    with closing(connect()) as connection:

        connection.row_factory = sqlite3.Row

        return connection.execute(
            f"""
            SELECT {TRADE_COLUMNS}
            FROM trades
            WHERE id = ?
            AND user_id IS ?
            """,
            (
                trade_id,
                user_id
            )
        ).fetchone()