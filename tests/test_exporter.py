import csv
import pytest
import exporter


@pytest.fixture
def sample_trades():
    return [
        {
            "id": 1,
            "symbol": "XAUUSD",
            "direction": "buy",
            "entry": 2600,
            "profit_loss": 40
        },
        {
            "id": 2,
            "symbol": "ETHUSDT",
            "direction": "sell",
            "entry": 2500,
            "profit_loss": -10
        }
    ]


def test_export_creates_file(tmp_path, monkeypatch, sample_trades):
    monkeypatch.setattr(exporter, "get_trades", lambda: sample_trades)

    filename = tmp_path / "trades.csv"

    exporter.export_trades(filename)

    assert filename.exists()


def test_export_trade_count(tmp_path, monkeypatch, sample_trades):
    monkeypatch.setattr(exporter, "get_trades", lambda: sample_trades)

    filename = tmp_path / "trades.csv"

    assert exporter.export_trades(filename) == 2


def test_export_headers(tmp_path, monkeypatch, sample_trades):
    monkeypatch.setattr(exporter, "get_trades", lambda: sample_trades)

    filename = tmp_path / "trades.csv"

    exporter.export_trades(filename)

    with open(filename, encoding="utf-8") as file:
        reader = csv.DictReader(file)

        assert reader.fieldnames == list(sample_trades[0].keys())


def test_export_trade_data(tmp_path, monkeypatch, sample_trades):
    monkeypatch.setattr(exporter, "get_trades", lambda: sample_trades)

    filename = tmp_path / "trades.csv"

    exporter.export_trades(filename)

    with open(filename, encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["symbol"] == "XAUUSD"
    assert rows[0]["profit_loss"] == "40"
    assert rows[1]["symbol"] == "ETHUSDT"
    assert rows[1]["profit_loss"] == "-10"


def test_export_empty_database(tmp_path, monkeypatch):
    monkeypatch.setattr(exporter, "get_trades", lambda: [])

    filename = tmp_path / "trades.csv"

    assert exporter.export_trades(filename) == 0
    assert not filename.exists()