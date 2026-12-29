def calculate_profit_loss(entry, exit_price, quantity, direction):
    if direction.lower() == "buy":
        return (exit_price - entry) * quantity

    elif direction.lower() == "sell":
        return (entry - exit_price) * quantity

    else:
        raise ValueError("Direction must be buy or sell.")


def calculate_risk_reward(entry, stop_loss, take_profit):
    risk = abs(entry - stop_loss)
    reward = abs(take_profit - entry)

    if risk == 0:
        raise ValueError("Risk cannot be zero.")

    return reward / risk