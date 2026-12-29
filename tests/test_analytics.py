import pytest

from analytics import (
    calculate_statistics,
    calculate_advanced_statistics
)


def test_total_trades():
    stats = calculate_statistics([15, -5, 20])
    assert stats["total_trades"] == 3


def test_net_profit():
    stats = calculate_statistics([15, -5, 20])
    assert stats["net_profit"] == 30


def test_win_rate():
    stats = calculate_statistics([15, -5, 20])
    assert stats["win_rate"] == pytest.approx(66.6667)


def test_maximum_drawdown():
    stats = calculate_advanced_statistics(
        [15, 40, -10, -10, 25, 5]
    )
    assert stats["max_drawdown"] == 20


def test_winning_streak():
    stats = calculate_advanced_statistics(
        [10, 20, 30, -5]
    )
    assert stats["longest_winning_streak"] == 3


def test_losing_streak():
    stats = calculate_advanced_statistics(
        [10, -5, -10, -15]
    )
    assert stats["longest_losing_streak"] == 3


def test_equity_curve():
    stats = calculate_advanced_statistics(
        [15, -5, 20]
    )
    assert stats["equity_curve"] == [0, 15, 10, 30]


def test_empty_advanced_statistics():
    stats = calculate_advanced_statistics([])

    assert stats["max_drawdown"] == 0
    assert stats["equity_curve"] == [0]
    assert stats["longest_winning_streak"] == 0
    assert stats["longest_losing_streak"] == 0