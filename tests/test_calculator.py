import pytest
from calculator import calculate_risk_reward


def test_buy_trade():
    result = calculate_risk_reward(2600, 2595, 2615)
    assert result == 3.0


def test_sell_trade():
    result = calculate_risk_reward(2600, 2605, 2585)
    assert result == 3.0


def test_equal_risk_reward():
    result = calculate_risk_reward(2600, 2595, 2605)
    assert result == 1.0


def test_zero_risk():
    with pytest.raises(ValueError, match="Risk cannot be zero"):
        calculate_risk_reward(2600, 2600, 2615)


def test_zero_reward():
    result = calculate_risk_reward(2600, 2595, 2600)
    assert result == 0.0


def test_decimal_prices():
    result = calculate_risk_reward(1.1050, 1.1040, 1.1080)
    assert result == pytest.approx(3.0)
