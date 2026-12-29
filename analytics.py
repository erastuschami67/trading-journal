def calculate_statistics(profits):
    total_trades = len(profits)

    wins = [p for p in profits if p > 0]
    losses = [p for p in profits if p < 0]
    breakeven = [p for p in profits if p == 0]

    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    net_profit = sum(profits)

    win_rate = (
        len(wins) / total_trades * 100
        if total_trades else 0
    )

    average_win = gross_profit / len(wins) if wins else 0
    average_loss = gross_loss / len(losses) if losses else 0

    profit_factor = (
        gross_profit / gross_loss
        if gross_loss else float("inf") if gross_profit else 0
    )

    expectancy = (
        net_profit / total_trades
        if total_trades else 0
    )

    return {
        "total_trades": total_trades,
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "breakeven_trades": len(breakeven),
        "win_rate": win_rate,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "net_profit": net_profit,
        "average_win": average_win,
        "average_loss": average_loss,
        "profit_factor": profit_factor,
        "expectancy": expectancy
    }
def calculate_advanced_statistics(profits):
    equity = 0
    peak = 0
    max_drawdown = 0
    equity_curve = [0]

    winning_streak = 0
    losing_streak = 0

    longest_winning_streak = 0
    longest_losing_streak = 0

    for profit in profits:
        equity += profit
        equity_curve.append(equity)

        peak = max(peak, equity)
        drawdown = peak - equity

        max_drawdown = max(max_drawdown, drawdown)

        if profit > 0:
            winning_streak += 1
            losing_streak = 0

        elif profit < 0:
            losing_streak += 1
            winning_streak = 0

        else:
            winning_streak = 0
            losing_streak = 0

        longest_winning_streak = max(
            longest_winning_streak,
            winning_streak
        )

        longest_losing_streak = max(
            longest_losing_streak,
            losing_streak
        )

    return {
        "equity_curve": equity_curve,
        "max_drawdown": max_drawdown,
        "longest_winning_streak": longest_winning_streak,
        "longest_losing_streak": longest_losing_streak
    }