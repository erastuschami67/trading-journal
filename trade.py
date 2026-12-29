from calculator import calculate_profit_loss, calculate_risk_reward


class Trade:

    def __init__(self, symbol, direction, entry, stop_loss,
                 take_profit, quantity):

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
            self.take_profit
        )

    def profit_loss(self, exit_price):
        return calculate_profit_loss(
            self.entry,
            exit_price,
            self.quantity,
            self.direction
        )

    def display(self):
        print(f"Symbol: {self.symbol}")
        print(f"Direction: {self.direction.upper()}")
        print(f"Entry: {self.entry}")
        print(f"Stop Loss: {self.stop_loss}")
        print(f"Take Profit: {self.take_profit}")
        print(f"Quantity: {self.quantity}")
        print(f"Risk/Reward: 1:{self.risk_reward():.2f}")