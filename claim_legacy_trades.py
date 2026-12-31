import argparse
import sqlite3

from contextlib import closing

import database


def claim_legacy_trades(
    username: str,
    trade_ids: list[int],
    *,
    apply: bool = False,
) -> list[int]:

    username = username.strip().lower()

    trade_ids = sorted(set(trade_ids))

    if not username:
        raise ValueError("Username cannot be empty.")

    if not trade_ids or any(
        trade_id <= 0 for trade_id in trade_ids
    ):
        raise ValueError("Valid trade IDs are required.")

    mode = "rw" if apply else "ro"

    database_uri = (
        database.DATABASE_NAME.resolve().as_uri()
        + f"?mode={mode}"
    )

    with closing(
        sqlite3.connect(database_uri, uri=True)
    ) as connection:

        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute(
            "BEGIN IMMEDIATE" if apply else "BEGIN"
        )

        with connection:

            user = connection.execute(
                """
                SELECT id
                FROM users
                WHERE username = ? COLLATE NOCASE
                """,
                (username,),
            ).fetchone()

            if user is None:
                raise ValueError("User not found.")

            user_id = user[0]

            placeholders = ", ".join(
                "?" for _ in trade_ids
            )

            rows = connection.execute(
                f"""
                SELECT id, user_id
                FROM trades
                WHERE id IN ({placeholders})
                ORDER BY id
                """,
                trade_ids,
            ).fetchall()

            if len(rows) != len(trade_ids):
                raise ValueError(
                    "One or more trades do not exist."
                )

            pending_ids = []

            for trade_id, owner_id in rows:

                if owner_id is None:

                    pending_ids.append(trade_id)

                elif owner_id != user_id:

                    raise ValueError(
                        f"Trade {trade_id} belongs to another user."
                    )

            if apply and pending_ids:

                pending_placeholders = ", ".join(
                    "?" for _ in pending_ids
                )

                cursor = connection.execute(
                    f"""
                    UPDATE trades
                    SET user_id = ?
                    WHERE user_id IS NULL
                    AND id IN ({pending_placeholders})
                    """,
                    (user_id, *pending_ids),
                )

                if cursor.rowcount != len(pending_ids):

                    raise RuntimeError(
                        "Unexpected migration count."
                    )

            return pending_ids


def main():

    parser = argparse.ArgumentParser(
        description="Assign historical trades to an existing user."
    )

    parser.add_argument(
        "--username",
        required=True,
    )

    parser.add_argument(
        "--trade-ids",
        nargs="+",
        type=int,
        required=True,
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the migration instead of previewing it.",
    )

    args = parser.parse_args()

    try:

        migrated_ids = claim_legacy_trades(
            username=args.username,
            trade_ids=args.trade_ids,
            apply=args.apply,
        )

    except (
        ValueError,
        RuntimeError,
        sqlite3.Error,
    ) as error:

        parser.exit(
            1,
            f"Migration failed: {error}\n",
        )

    print(f"Target account: {args.username}")
    print(f"Trade IDs: {migrated_ids}")
    print(f"Trade count: {len(migrated_ids)}")

    if args.apply:

        print("Migration completed successfully.")

    else:

        print("Preview only. No changes were made.")


if __name__ == "__main__":
    main()