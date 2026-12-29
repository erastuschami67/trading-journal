from analytics import calculate_advanced_statistics
from exporter import export_trades
from database import search_trades
from database import update_trade
from calculator import calculate_profit_loss, calculate_risk_reward
from database import delete_trade
from analytics import calculate_statistics
from database import get_trade_profits
import math
from trade import Trade
from database import initialize_database, save_trade, get_trades


def add_trade():
    print("\n--- Add New Trade ---")

    symbol = input("Trading symbol: ").strip().upper()
    direction = input("Direction (buy/sell): ").strip().lower()

    if not symbol:
        raise ValueError("Symbol cannot be empty.")

    if direction not in ("buy", "sell"):
        raise ValueError("Invalid trade direction.")

    entry = float(input("Entry price: "))
    stop_loss = float(input("Stop loss: "))
    take_profit = float(input("Take profit: "))
    quantity = float(input("Quantity (asset units): "))

    values = (entry, stop_loss, take_profit, quantity)

    if not all(math.isfinite(v) and v > 0 for v in values):
        raise ValueError("Values must be finite and positive.")

    if direction == "buy" and not stop_loss < entry < take_profit:
        raise ValueError("Invalid buy trade levels.")

    if direction == "sell" and not take_profit < entry < stop_loss:
        raise ValueError("Invalid sell trade levels.")

    trade = Trade(
        symbol,
        direction,
        entry,
        stop_loss,
        take_profit,
        quantity
    )

    print("\n--- Trade Summary ---")
    trade.display()

    exit_price = float(input("\nExit price: "))

    if not math.isfinite(exit_price) or exit_price <= 0:
        raise ValueError("Invalid exit price.")

    profit = trade.profit_loss(exit_price)

    print(f"Profit/Loss: {profit:.2f}")

    save_trade(trade, exit_price)

    print("Trade saved successfully!")


def view_trades():
    trades = get_trades()

    if not trades:
        print("No trades recorded.")
        return

    for trade in trades:
        print(f"\n--- Trade #{trade['id']} ---")
        print(f"Symbol: {trade['symbol']}")
        print(f"Direction: {trade['direction'].upper()}")
        print(f"Entry: {trade['entry']}")
        print(f"Stop Loss: {trade['stop_loss']}")
        print(f"Take Profit: {trade['take_profit']}")
        print(f"Quantity: {trade['quantity']}")
        print(f"Exit Price: {trade['exit_price']}")
        print(f"Risk/Reward: 1:{trade['risk_reward']:.2f}")
        print(f"Profit/Loss: {trade['profit_loss']:.2f}")
        print(f"Date: {trade['created_at']} UTC")

def show_performance():
    profits = get_trade_profits()

    if not profits:
        print("No trades recorded yet.")
        return

    stats = calculate_statistics(profits)

    print("\n===== PERFORMANCE DASHBOARD =====")
    print(f"Total trades: {stats['total_trades']}")
    print(f"Winning trades: {stats['winning_trades']}")
    print(f"Losing trades: {stats['losing_trades']}")
    print(f"Breakeven trades: {stats['breakeven_trades']}")
    print(f"Win rate: {stats['win_rate']:.2f}%")
    print(f"Gross profit: {stats['gross_profit']:.2f}")
    print(f"Gross loss: {stats['gross_loss']:.2f}")
    print(f"Net profit: {stats['net_profit']:.2f}")
    print(f"Average win: {stats['average_win']:.2f}")
    print(f"Average loss: {stats['average_loss']:.2f}")
    print(f"Profit factor: {stats['profit_factor']}")
    print(f"Expectancy: {stats['expectancy']:.2f}")
    advanced = calculate_advanced_statistics(get_trade_profits())

    print("\n--- Advanced Performance ---")

    print(f"Maximum drawdown: {advanced['max_drawdown']:.2f}")

    print(f"Longest winning streak: {advanced['longest_winning_streak']}")

    print(f"Longest losing streak: {advanced['longest_losing_streak']}")

    print(f"Equity curve: {advanced['equity_curve']}")
def remove_trade():
    print("\n--- Delete Trade ---")

    view_trades()

    try:
        trade_id = int(input("Enter trade ID to delete: "))

        if trade_id <= 0:
            print("Invalid trade ID.")
            return

        confirmation = input(
            f"Delete trade {trade_id}? (yes/no): "
        ).strip().lower()

        if confirmation != "yes":
            print("Deletion cancelled.")
            return

        if delete_trade(trade_id):
            print("Trade deleted successfully!")
        else:
            print("Trade not found.")

    except ValueError:
        print("Please enter a valid numeric trade ID.")
def edit_trade():
    print("\n--- Edit Trade ---")

    view_trades()

    try:
        trade_id = int(input("Enter trade ID to edit: "))

        if trade_id <= 0:
            print("Invalid trade ID.")
            return

        symbol = input("Trading symbol: ").strip().upper()
        direction = input("Direction (buy/sell): ").strip().lower()

        if not symbol:
            raise ValueError("Symbol cannot be empty.")

        if direction not in ("buy", "sell"):
            raise ValueError("Direction must be buy or sell.")

        entry = float(input("New entry price: "))
        stop_loss = float(input("New stop loss: "))
        take_profit = float(input("New take profit: "))
        quantity = float(input("New quantity: "))
        exit_price = float(input("New exit price: "))

        values = [entry, stop_loss, take_profit, quantity, exit_price]

        if any(not math.isfinite(v) or v <= 0 for v in values):
            raise ValueError("Values must be finite and positive.")

        if direction == "buy" and not stop_loss < entry < take_profit:
            raise ValueError("Invalid buy trade levels.")

        if direction == "sell" and not take_profit < entry < stop_loss:
            raise ValueError("Invalid sell trade levels.")

        profit_loss = calculate_profit_loss(
            entry, exit_price, quantity, direction
        )

        risk_reward = calculate_risk_reward(
            entry, stop_loss, take_profit
        )

        confirmation = input(
            "Save changes? (yes/no): "
        ).strip().lower()

        if confirmation != "yes":
            print("Update cancelled.")
            return

        if update_trade(
            trade_id,
            symbol,
            direction,
            entry,
            stop_loss,
            take_profit,
            quantity,
            exit_price,
            profit_loss,
            risk_reward
        ):
            print("Trade updated successfully!")
        else:
            print("Trade not found.")

    except ValueError as error:
        print(f"Error: {error}")
def find_trades():
    print("\n--- Search Trades ---")

    symbol = input("Enter trading symbol: ").strip().upper()

    if not symbol:
        print("Symbol cannot be empty.")
        return

    trades = search_trades(symbol)

    if not trades:
        print("No matching trades found.")
        return

    print(f"\nFound {len(trades)} matching trade(s).")

    for trade in trades:
        print("\n-------------------------")
        print(f"Trade ID: {trade['id']}")
        print(f"Symbol: {trade['symbol']}")
        print(f"Direction: {trade['direction'].upper()}")
        print(f"Entry: {trade['entry']}")
        print(f"Stop Loss: {trade['stop_loss']}")
        print(f"Take Profit: {trade['take_profit']}")
        print(f"Quantity: {trade['quantity']}")
        print(f"Exit Price: {trade['exit_price']}")
        print(f"Risk/Reward: 1:{trade['risk_reward']:.2f}")
        print(f"Profit/Loss: {trade['profit_loss']:.2f}")
        print(f"Date: {trade['created_at']} UTC")
def export_trade_history():
    print("\n--- Export Trade History ---")

    try:
        count = export_trades()

        if count == 0:
            print("No trades available to export.")
        else:
            print(f"{count} trade(s) exported successfully!")
            print("File: trades_export.csv")

    except OSError as error:
        print(f"Export failed: {error}")
def main():
    initialize_database()

    while True:
        print("\n===== TRADING JOURNAL =====")
        print("1. Add trade")
        print("2. View trades")
        print("3. View performance")
        print("4. Delete trade")
        print("5. Edit trade")
        print("6. Search trades")
        print("7. Export trades")
        print("8. Exit")

        choice = input("Select an option: ")

        if choice == "1":
            try:
                add_trade()
            except ValueError as error:
                print(f"Error: {error}")

        elif choice == "2":
            view_trades()

        elif choice == "3":
            show_performance()

        elif choice == "4":
            remove_trade()

        elif choice == "5":
            edit_trade()

        elif choice == "6":
            find_trades()

        elif choice == "7":
            export_trade_history()

        elif choice == "8":
            print("Trading journal closed.")
            break

        else:
            print("Invalid option. Try again.")


if __name__ == "__main__":
    main()