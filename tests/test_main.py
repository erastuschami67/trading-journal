import pytest
from unittest.mock import Mock

import main


def mock_inputs(monkeypatch, values):
    responses = iter(values)
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(responses)
    )


@pytest.fixture
def sample_trade():
    return {
        "id": 1,
        "symbol": "XAUUSD",
        "direction": "buy",
        "entry": 2000.0,
        "stop_loss": 1990.0,
        "take_profit": 2020.0,
        "quantity": 2.0,
        "exit_price": 2020.0,
        "risk_reward": 2.0,
        "profit_loss": 40.0,
        "created_at": "2026-12-29 10:00:00"
    }


# ==========================================
# ADD TRADE TESTS
# ==========================================

@pytest.mark.parametrize(
    "direction,stop,target,exit_price",
    [
        ("buy", "1990", "2020", "2020"),
        ("sell", "2010", "1980", "1980")
    ]
)
def test_add_valid_trade(
    monkeypatch, capsys,
    direction, stop, target, exit_price
):
    mock_inputs(monkeypatch, [
        " xauusd ", direction, "2000",
        stop, target, "2", exit_price
    ])

    save = Mock()
    monkeypatch.setattr(main, "save_trade", save)

    main.add_trade()

    save.assert_called_once()

    trade, saved_exit = save.call_args.args
    assert saved_exit == float(exit_price)
    assert trade.profit_loss(saved_exit) == 40.0

    output = capsys.readouterr().out
    assert "Trade saved successfully!" in output
    assert "Profit/Loss: 40.00" in output


@pytest.mark.parametrize(
    "values,message",
    [
        (
            ["", "buy"],
            "Symbol cannot be empty."
        ),
        (
            ["XAUUSD", "invalid"],
            "Invalid trade direction."
        ),
        (
            ["XAUUSD", "buy", "0", "1990", "2020", "2"],
            "Values must be finite and positive."
        ),
        (
            ["XAUUSD", "buy", "nan", "1990", "2020", "2"],
            "Values must be finite and positive."
        ),
        (
            ["XAUUSD", "buy", "2000", "2010", "2020", "2"],
            "Invalid buy trade levels."
        ),
        (
            ["XAUUSD", "sell", "2000", "1990", "1980", "2"],
            "Invalid sell trade levels."
        ),
        (
            ["XAUUSD", "buy", "2000", "1990", "2020", "2", "0"],
            "Invalid exit price."
        )
    ]
)
def test_add_invalid_trade(monkeypatch, values, message):
    mock_inputs(monkeypatch, values)

    save = Mock()
    monkeypatch.setattr(main, "save_trade", save)

    with pytest.raises(ValueError, match=message):
        main.add_trade()

    save.assert_not_called()


# ==========================================
# VIEW TRADE TESTS
# ==========================================

def test_view_empty_trades(monkeypatch, capsys):
    monkeypatch.setattr(main, "get_trades", lambda: [])

    main.view_trades()

    assert "No trades recorded." in capsys.readouterr().out


def test_view_existing_trades(
    monkeypatch, capsys, sample_trade
):
    monkeypatch.setattr(
        main, "get_trades", lambda: [sample_trade]
    )

    main.view_trades()

    output = capsys.readouterr().out

    assert "XAUUSD" in output
    assert "BUY" in output
    assert "Profit/Loss: 40.00" in output
    assert "Risk/Reward: 1:2.00" in output


# ==========================================
# PERFORMANCE TESTS
# ==========================================

def test_empty_performance(monkeypatch, capsys):
    monkeypatch.setattr(
        main, "get_trade_profits", lambda: []
    )

    main.show_performance()

    assert "No trades recorded yet." in capsys.readouterr().out


def test_performance_dashboard(monkeypatch, capsys):
    monkeypatch.setattr(
        main,
        "get_trade_profits",
        lambda: [100, -50, 150, 0]
    )

    main.show_performance()

    output = capsys.readouterr().out

    assert "PERFORMANCE DASHBOARD" in output
    assert "Total trades: 4" in output
    assert "Net profit: 200.00" in output
    assert "Maximum drawdown:" in output
    assert "Equity curve:" in output


# ==========================================
# DELETE TRADE TESTS
# ==========================================

@pytest.mark.parametrize(
    "values,result,message,called",
    [
        (
            ["1", "yes"], True,
            "Trade deleted successfully!", True
        ),
        (
            ["99", "yes"], False,
            "Trade not found.", True
        ),
        (
            ["1", "no"], True,
            "Deletion cancelled.", False
        ),
        (
            ["0"], False,
            "Invalid trade ID.", False
        ),
        (
            ["abc"], False,
            "Please enter a valid numeric trade ID.", False
        )
    ]
)
def test_remove_trade(
    monkeypatch, capsys,
    values, result, message, called
):
    mock_inputs(monkeypatch, values)

    monkeypatch.setattr(main, "view_trades", Mock())

    delete = Mock(return_value=result)
    monkeypatch.setattr(main, "delete_trade", delete)

    main.remove_trade()

    assert message in capsys.readouterr().out

    if called:
        delete.assert_called_once_with(int(values[0]))
    else:
        delete.assert_not_called()


# ==========================================
# EDIT TRADE TESTS
# ==========================================

@pytest.mark.parametrize(
    "confirmation,result,message",
    [
        ("yes", True, "Trade updated successfully!"),
        ("yes", False, "Trade not found."),
        ("no", True, "Update cancelled.")
    ]
)
def test_edit_trade(
    monkeypatch, capsys,
    confirmation, result, message
):
    mock_inputs(monkeypatch, [
        "1", "XAUUSD", "buy",
        "2000", "1990", "2020",
        "2", "2020", confirmation
    ])

    monkeypatch.setattr(main, "view_trades", Mock())

    update = Mock(return_value=result)
    monkeypatch.setattr(main, "update_trade", update)

    main.edit_trade()

    assert message in capsys.readouterr().out

    if confirmation == "yes":
        update.assert_called_once_with(
            1, "XAUUSD", "buy",
            2000.0, 1990.0, 2020.0,
            2.0, 2020.0, 40.0, 2.0
        )
    else:
        update.assert_not_called()


@pytest.mark.parametrize(
    "values,message",
    [
        (["0"], "Invalid trade ID."),
        (["abc"], "Error:"),
        (["1", "", "buy"], "Symbol cannot be empty."),
        (
            ["1", "XAUUSD", "invalid"],
            "Direction must be buy or sell."
        ),
        (
            ["1", "XAUUSD", "buy",
             "0", "1990", "2020", "2", "2020"],
            "Values must be finite and positive."
        ),
        (
            ["1", "XAUUSD", "buy",
             "2000", "2010", "2020", "2", "2020"],
            "Invalid buy trade levels."
        ),
        (
            ["1", "XAUUSD", "sell",
             "2000", "1990", "1980", "2", "1980"],
            "Invalid sell trade levels."
        )
    ]
)
def test_edit_invalid_trade(
    monkeypatch, capsys, values, message
):
    mock_inputs(monkeypatch, values)

    monkeypatch.setattr(main, "view_trades", Mock())

    update = Mock()
    monkeypatch.setattr(main, "update_trade", update)

    main.edit_trade()

    assert message in capsys.readouterr().out
    update.assert_not_called()


# ==========================================
# SEARCH TRADE TESTS
# ==========================================

def test_search_empty_symbol(monkeypatch, capsys):
    mock_inputs(monkeypatch, [""])

    search = Mock()
    monkeypatch.setattr(main, "search_trades", search)

    main.find_trades()

    assert "Symbol cannot be empty." in capsys.readouterr().out
    search.assert_not_called()


def test_search_no_results(monkeypatch, capsys):
    mock_inputs(monkeypatch, ["BTCUSD"])

    monkeypatch.setattr(
        main, "search_trades", lambda symbol: []
    )

    main.find_trades()

    assert "No matching trades found." in capsys.readouterr().out


def test_search_existing_trade(
    monkeypatch, capsys, sample_trade
):
    mock_inputs(monkeypatch, [" xauusd "])

    search = Mock(return_value=[sample_trade])
    monkeypatch.setattr(main, "search_trades", search)

    main.find_trades()

    search.assert_called_once_with("XAUUSD")

    output = capsys.readouterr().out

    assert "Found 1 matching trade(s)." in output
    assert "XAUUSD" in output
    assert "Profit/Loss: 40.00" in output


# ==========================================
# EXPORT TESTS
# ==========================================

@pytest.mark.parametrize(
    "count,message",
    [
        (0, "No trades available to export."),
        (3, "3 trade(s) exported successfully!")
    ]
)
def test_export_history(
    monkeypatch, capsys, count, message
):
    monkeypatch.setattr(
        main, "export_trades", lambda: count
    )

    main.export_trade_history()

    assert message in capsys.readouterr().out


def test_export_failure(monkeypatch, capsys):
    export = Mock(side_effect=OSError("Permission denied"))

    monkeypatch.setattr(main, "export_trades", export)

    main.export_trade_history()

    assert "Export failed: Permission denied" in (
        capsys.readouterr().out
    )


# ==========================================
# MAIN MENU TESTS
# ==========================================

def test_main_menu_all_options(monkeypatch, capsys):
    mock_inputs(monkeypatch, [
        "1", "2", "3", "4",
        "5", "6", "7", "99", "8"
    ])

    initialize = Mock()

    monkeypatch.setattr(
        main, "initialize_database", initialize
    )

    functions = [
        "add_trade",
        "view_trades",
        "show_performance",
        "remove_trade",
        "edit_trade",
        "find_trades",
        "export_trade_history"
    ]

    mocks = {}

    for name in functions:
        mocks[name] = Mock()
        monkeypatch.setattr(main, name, mocks[name])

    main.main()

    initialize.assert_called_once()

    for function in mocks.values():
        function.assert_called_once()

    output = capsys.readouterr().out

    assert "Invalid option. Try again." in output
    assert "Trading journal closed." in output


def test_main_handles_invalid_trade(monkeypatch, capsys):
    mock_inputs(monkeypatch, ["1", "8"])

    monkeypatch.setattr(
        main, "initialize_database", Mock()
    )

    monkeypatch.setattr(
        main,
        "add_trade",
        Mock(side_effect=ValueError("Invalid trade"))
    )

    main.main()

    output = capsys.readouterr().out

    assert "Error: Invalid trade" in output
    assert "Trading journal closed." in output