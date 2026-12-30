import math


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


def calculate_position_size(
    account_balance,
    risk_percentage,
    entry,
    stop_loss,
    take_profit,
    direction,
):

    # Validate numeric inputs
    values = {
        "Account balance": account_balance,
        "Risk percentage": risk_percentage,
        "Entry price": entry,
        "Stop loss": stop_loss,
        "Take profit": take_profit,
    }

    for name, value in values.items():

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(
                f"{name} must be a positive finite number."
            )

    if risk_percentage > 100:
        raise ValueError(
            "Risk percentage cannot exceed 100."
        )

    # Validate trade direction
    if not isinstance(direction, str):
        raise ValueError("Direction must be buy or sell.")

    direction = direction.strip().lower()

    if direction not in ("buy", "sell"):
        raise ValueError("Direction must be buy or sell.")

    # Validate BUY setup
    if direction == "buy":

        if stop_loss >= entry:
            raise ValueError(
                "For a BUY trade, stop loss must be below entry."
            )

        if take_profit <= entry:
            raise ValueError(
                "For a BUY trade, take profit must be above entry."
            )

    # Validate SELL setup
    if direction == "sell":

        if stop_loss <= entry:
            raise ValueError(
                "For a SELL trade, stop loss must be above entry."
            )

        if take_profit >= entry:
            raise ValueError(
                "For a SELL trade, take profit must be below entry."
            )

    # Calculate risk amount
    risk_amount = account_balance * (risk_percentage / 100)

    # Calculate stop and target distances
    stop_distance = abs(entry - stop_loss)
    target_distance = abs(take_profit - entry)

    # Calculate position size in asset units
    position_size = risk_amount / stop_distance

    # Calculate risk-to-reward ratio
    risk_reward = calculate_risk_reward(
        entry,
        stop_loss,
        take_profit,
    )

    # Calculate potential profit
    potential_profit = calculate_profit_loss(
        entry,
        take_profit,
        position_size,
        direction,
    )

    # Calculate potential loss
    potential_loss = abs(
        calculate_profit_loss(
            entry,
            stop_loss,
            position_size,
            direction,
        )
    )

    # Calculate position notional value
    position_value = position_size * entry

    # Prepare results
    result = {
        "direction": direction,
        "account_balance": account_balance,
        "risk_percentage": risk_percentage,
        "risk_amount": risk_amount,
        "entry": entry,
        "stop_loss": stop_loss,
        "take_profit": take_profit,
        "stop_distance": stop_distance,
        "target_distance": target_distance,
        "position_size": position_size,
        "position_value": position_value,
        "risk_reward": risk_reward,
        "potential_profit": potential_profit,
        "potential_loss": potential_loss,
    }

    # Prevent invalid numeric results
    for value in result.values():

        if isinstance(value, (int, float)):
            if not math.isfinite(value):
                raise ValueError(
                    "Calculation produced an invalid result."
                )

    return result