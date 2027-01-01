import json
from collections.abc import Mapping

from calculator import (
    calculate_profit_loss,
    calculate_risk_reward,
)


JOURNAL_FIELDS = (
    "strategy",
    "timeframe",
    "trading_session",
    "setup_tags",
    "plan_followed",
    "notes",
)


def encode_journal_fields(journal=None):
    """Prepare supplied journal fields for database storage."""

    if journal is None:
        return {}

    if not isinstance(journal, Mapping):
        raise ValueError("Journal details must be a mapping.")

    if set(journal) - set(JOURNAL_FIELDS):
        raise ValueError("Unknown journal field.")

    values = {}

    for field in JOURNAL_FIELDS:

        if field not in journal:
            continue

        value = journal[field]

        if field == "setup_tags":

            if not isinstance(value, list) or not all(
                isinstance(tag, str) for tag in value
            ):
                raise ValueError(
                    "Setup tags must be a list of strings."
                )

            values[field] = json.dumps(
                value,
                ensure_ascii=False,
            )

        else:

            if value is not None and not isinstance(value, str):
                raise ValueError(
                    f"{field} must be a string or None."
                )

            if field == "plan_followed" and value not in (
                None,
                "yes",
                "no",
                "partial",
            ):
                raise ValueError("Invalid plan adherence value.")

            values[field] = value

    return values


class Trade:

    def __init__(
        self,
        symbol,
        direction,
        entry,
        stop_loss,
        take_profit,
        quantity,
    ):

        self.symbol = symbol
        self.direction = direction
        self.entry = entry
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.quantity = quantity

    def risk_reward(self):

        return calculate_risk_reward(
            self.entry,
            self.stop_loss,
            self.take_profit,
        )

    def profit_loss(self, exit_price):

        return calculate_profit_loss(
            self.entry,
            exit_price,
            self.quantity,
            self.direction,
        )

    def display(self):

        print(f"Symbol: {self.symbol}")
        print(f"Direction: {self.direction.upper()}")
        print(f"Entry: {self.entry}")
        print(f"Stop Loss: {self.stop_loss}")
        print(f"Take Profit: {self.take_profit}")
        print(f"Quantity: {self.quantity}")
        print(f"Risk/Reward: 1:{self.risk_reward():.2f}")