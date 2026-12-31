from psycopg.rows import dict_row

from postgres_database import connect_postgres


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
    TO_CHAR(
        created_at AT TIME ZONE 'UTC',
        'YYYY-MM-DD HH24:MI:SS'
    ) AS created_at
"""


# Save a trade

def save_trade(
    trade,
    exit_price,
    user_id=None
):

    with connect_postgres() as connection:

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
                risk_reward,
                user_id
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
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
        ))


# Retrieve trade records

def get_trades(user_id=None):

    with connect_postgres() as connection:

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                f"""
                SELECT {TRADE_COLUMNS}
                FROM trades
                WHERE user_id IS NOT DISTINCT FROM %s
                ORDER BY id DESC
                """,
                (user_id,)
            )

            return cursor.fetchall()


# Retrieve trade profits

def get_trade_profits(user_id=None):

    with connect_postgres() as connection:

        rows = connection.execute("""
            SELECT profit_loss
            FROM trades
            WHERE user_id IS NOT DISTINCT FROM %s
            ORDER BY created_at ASC, id ASC
        """, (user_id,)).fetchall()

        return [row[0] for row in rows]


# Delete a trade

def delete_trade(
    trade_id,
    user_id=None
):

    with connect_postgres() as connection:

        cursor = connection.execute("""
            DELETE FROM trades
            WHERE id = %s
            AND user_id IS NOT DISTINCT FROM %s
        """, (
            trade_id,
            user_id,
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
    user_id=None
):

    with connect_postgres() as connection:

        cursor = connection.execute("""
            UPDATE trades
            SET symbol = %s,
                direction = %s,
                entry = %s,
                stop_loss = %s,
                take_profit = %s,
                quantity = %s,
                exit_price = %s,
                profit_loss = %s,
                risk_reward = %s
            WHERE id = %s
            AND user_id IS NOT DISTINCT FROM %s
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
            trade_id,
            user_id,
        ))

        return cursor.rowcount > 0


# Search trades by symbol

def search_trades(
    symbol,
    user_id=None
):

    with connect_postgres() as connection:

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                f"""
                SELECT {TRADE_COLUMNS}
                FROM trades
                WHERE UPPER(symbol) = UPPER(%s)
                AND user_id IS NOT DISTINCT FROM %s
                ORDER BY id DESC
                """,
                (
                    symbol.strip(),
                    user_id,
                )
            )

            return cursor.fetchall()


# Retrieve a specific trade

def get_trade_by_id(
    trade_id,
    user_id=None
):

    with connect_postgres() as connection:

        with connection.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(
                f"""
                SELECT {TRADE_COLUMNS}
                FROM trades
                WHERE id = %s
                AND user_id IS NOT DISTINCT FROM %s
                """,
                (
                    trade_id,
                    user_id,
                )
            )

            return cursor.fetchone()