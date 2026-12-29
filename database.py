import sqlite3
from pathlib import Path
from contextlib import closing


DATABASE_NAME = Path(__file__).with_name("trading_journal.db")


def connect():
    return sqlite3.connect(DATABASE_NAME)


def initialize_database():
    with closing(connect()) as connection:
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
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()


def save_trade(trade, exit_price):
    with closing(connect()) as connection:
        connection.execute("""
            INSERT INTO trades (
                symbol, direction, entry,
                stop_loss, take_profit, quantity,
                exit_price, profit_loss, risk_reward
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trade.symbol,
            trade.direction,
            trade.entry,
            trade.stop_loss,
            trade.take_profit,
            trade.quantity,
            exit_price,
            trade.profit_loss(exit_price),
            trade.risk_reward()
        ))

        connection.commit()


def get_trades():
    with closing(connect()) as connection:
        connection.row_factory = sqlite3.Row

        return connection.execute(
            "SELECT * FROM trades ORDER BY id DESC"
        ).fetchall()


def get_trade_profits():
    with closing(connect()) as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT profit_loss FROM trades ORDER BY created_at ASC, id ASC")

        rows = cursor.fetchall()

    return [row[0] for row in rows]
def delete_trade(trade_id):
    with closing(connect()) as conn:
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM trades WHERE id = ?",
            (trade_id,)
        )

        conn.commit()

        return cursor.rowcount > 0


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
    risk_reward
):
    with closing(connect()) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE trades
            SET symbol = ?,
                direction = ?,
                entry = ?,
                stop_loss = ?,
                take_profit = ?,
                quantity = ?,
                exit_price = ?,
                profit_loss = ?,
                risk_reward = ?
            WHERE id = ?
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
            trade_id
        ))

        conn.commit()

        return cursor.rowcount > 0
def search_trades(symbol):
    with closing(connect()) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM trades
            WHERE UPPER(symbol) = UPPER(?)
            ORDER BY id DESC
            """,
            (symbol.strip(),)
        )

        return cursor.fetchall()

def get_trade_by_id(trade_id):
    with closing(connect()) as connection:
        connection.row_factory = sqlite3.Row

        return connection.execute(
            "SELECT * FROM trades WHERE id = ?",
            (trade_id,)
        ).fetchone()