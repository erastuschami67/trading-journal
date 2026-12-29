import csv
from database import get_trades


def export_trades(filename="trades_export.csv"):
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

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for trade in trades:
            writer.writerow(dict(trade))

    return len(trades)