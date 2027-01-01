import csv
import io

from database import get_trades
from trade import JOURNAL_FIELDS


EXPORT_FIELDS = [
    "id",
    "symbol",
    "direction",
    "entry",
    "stop_loss",
    "take_profit",
    "quantity",
    "exit_price",
    "profit_loss",
    "risk_reward",
    "created_at",
    *JOURNAL_FIELDS,
]


def sanitize_csv_value(value):
    """
    Reduce the risk of spreadsheet formula injection.

    Preserve numeric values, including negative profits
    and losses, while protecting untrusted text.
    """

    if not isinstance(value, str):
        return value

    dangerous_prefixes = (
        "=",
        "+",
        "-",
        "@",
        "＝",
        "＋",
        "－",
        "＠",
    )

    if value.startswith(("\t", "\r", "\n")):
        return "'" + value

    if value.lstrip().startswith(dangerous_prefixes):
        return "'" + value

    return value


def write_trade_rows(file, trades, fieldnames):
    """
    Write trade records to a CSV-compatible file object.
    """

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()

    for trade in trades:
        trade_data = dict(trade)

        safe_trade = {
            field: sanitize_csv_value(
                trade_data.get(field, "")
            )
            for field in fieldnames
        }

        writer.writerow(safe_trade)


def export_trades(filename="trades_export.csv"):
    """
    Export trades to a local CSV file.

    Returns the number of exported trades.
    """

    trades = get_trades()

    if not trades:
        return 0

    fieldnames = list(trades[0].keys())

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        write_trade_rows(
            file,
            trades,
            fieldnames
        )

    return len(trades)


def build_trades_csv(trades):
    """
    Generate CSV content in memory for browser downloads.

    Uses UTF-8 with BOM for improved Excel compatibility.
    Returns column headers even when no trades exist.
    """

    output = io.StringIO(newline="")

    write_trade_rows(
        output,
        trades,
        EXPORT_FIELDS
    )

    return output.getvalue().encode("utf-8-sig")