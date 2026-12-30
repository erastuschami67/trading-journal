import pytest

from calculator import calculate_position_size


def test_buy_position_size():

    result = calculate_position_size(
        1000, 1, 2500, 2490, 2530, "buy"
    )

    assert result["risk_amount"] == pytest.approx(10)
    assert result["position_size"] == pytest.approx(1)
    assert result["potential_profit"] == pytest.approx(30)
    assert result["potential_loss"] == pytest.approx(10)
    assert result["risk_reward"] == pytest.approx(3)


def test_sell_position_size():

    result = calculate_position_size(
        1000, 1, 2500, 2510, 2470, "sell"
    )

    assert result["risk_amount"] == pytest.approx(10)
    assert result["position_size"] == pytest.approx(1)
    assert result["potential_profit"] == pytest.approx(30)
    assert result["potential_loss"] == pytest.approx(10)
    assert result["risk_reward"] == pytest.approx(3)


@pytest.mark.parametrize(
    "balance,risk,entry,stop,target,direction",
    [
        (0, 1, 2500, 2490, 2530, "buy"),
        (-1000, 1, 2500, 2490, 2530, "buy"),
        (1000, 0, 2500, 2490, 2530, "buy"),
        (1000, 101, 2500, 2490, 2530, "buy"),
        (1000, 1, 0, 2490, 2530, "buy"),
        (1000, 1, 2500, 2500, 2530, "buy"),
        (1000, 1, 2500, 2510, 2530, "buy"),
        (1000, 1, 2500, 2490, 2480, "buy"),
        (1000, 1, 2500, 2490, 2470, "sell"),
        (1000, 1, 2500, 2510, 2530, "sell"),
        (1000, 1, 2500, 2490, 2530, "invalid"),
        (float("inf"), 1, 2500, 2490, 2530, "buy"),
    ],
)
def test_invalid_position_inputs(
    balance, risk, entry, stop, target, direction
):

    with pytest.raises(ValueError):
        calculate_position_size(
            balance, risk, entry, stop, target, direction
        )