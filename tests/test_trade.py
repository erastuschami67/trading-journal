import pytest
from trade import Trade


@pytest.fixture
def buy_trade():
    return Trade("XAUUSD", "buy", 2600, 2595, 2615, 2)


@pytest.fixture
def sell_trade():
    return Trade("XAUUSD", "sell", 2600, 2605, 2585, 2)


def test_trade_creation(buy_trade):
    assert buy_trade.symbol == "XAUUSD"
    assert buy_trade.direction == "buy"
    assert buy_trade.entry == 2600
    assert buy_trade.stop_loss == 2595
    assert buy_trade.take_profit == 2615
    assert buy_trade.quantity == 2


def test_buy_profit(buy_trade):
    assert buy_trade.profit_loss(2615) == 30.0


def test_buy_loss(buy_trade):
    assert buy_trade.profit_loss(2595) == -10.0


def test_sell_profit(sell_trade):
    assert sell_trade.profit_loss(2585) == 30.0


def test_sell_loss(sell_trade):
    assert sell_trade.profit_loss(2605) == -10.0


def test_breakeven(buy_trade):
    assert buy_trade.profit_loss(2600) == 0.0


def test_buy_risk_reward(buy_trade):
    assert buy_trade.risk_reward() == 3.0


def test_sell_risk_reward(sell_trade):
    assert sell_trade.risk_reward() == 3.0


def test_zero_risk():
    trade = Trade("XAUUSD", "buy", 2600, 2600, 2615, 2)

    with pytest.raises(ValueError):
        trade.risk_reward()


def test_trade_display(buy_trade, capsys):
    buy_trade.display()
    output = capsys.readouterr().out

    assert "Symbol: XAUUSD" in output
    assert "Direction: BUY" in output
    assert "Risk/Reward: 1:3.00" in output
