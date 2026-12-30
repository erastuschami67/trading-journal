import csv
import io

from exporter import build_trades_csv, EXPORT_FIELDS


def read_csv(content):
    text = content.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def test_csv_excel_encoding():
    content = build_trades_csv([])

    assert content.startswith(b"\xef\xbb\xbf")


def test_csv_empty_trades():
    content = build_trades_csv([])

    reader = csv.DictReader(
        io.StringIO(content.decode("utf-8-sig"))
    )

    assert reader.fieldnames == EXPORT_FIELDS
    assert list(reader) == []


def test_csv_trade_data():
    trades = [
        {
            "id": 1,
            "symbol": "XAUUSD",
            "direction": "buy",
            "entry": 2500,
            "profit_loss": 30,
        }
    ]

    rows = read_csv(build_trades_csv(trades))

    assert len(rows) == 1
    assert rows[0]["symbol"] == "XAUUSD"
    assert rows[0]["direction"] == "buy"
    assert rows[0]["entry"] == "2500"
    assert rows[0]["profit_loss"] == "30"


def test_csv_negative_profit_loss():
    trades = [
        {
            "id": 1,
            "symbol": "BTCUSDT",
            "profit_loss": -50,
        }
    ]

    rows = read_csv(build_trades_csv(trades))

    assert rows[0]["profit_loss"] == "-50"


def test_csv_formula_injection_protection():
    dangerous_values = [
        "=1+1",
        "+1+1",
        "-1+1",
        "@SUM(1,2)",
        "  =1+1",
        "\t=1+1",
    ]

    for value in dangerous_values:
        trades = [
            {
                "id": 1,
                "symbol": value,
            }
        ]

        rows = read_csv(build_trades_csv(trades))

        assert rows[0]["symbol"] == "'" + value


def test_csv_filtered_trades():
    trades = [
        {"id": 1, "symbol": "XAUUSD"},
        {"id": 2, "symbol": "BTCUSDT"},
        {"id": 3, "symbol": "XAUUSD"},
    ]

    filtered = [
        trade for trade in trades
        if trade["symbol"] == "XAUUSD"
    ]

    rows = read_csv(build_trades_csv(filtered))

    assert len(rows) == 2
    assert all(
        row["symbol"] == "XAUUSD"
        for row in rows
    )