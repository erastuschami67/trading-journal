# Trading Journal

![CI](https://github.com/erastuschami67/trading-journal/actions/workflows/ci.yml/badge.svg)
![Coverage](https://img.shields.io/badge/coverage-98.50%25-brightgreen)
![Tests](https://img.shields.io/badge/tests-71%20passed-brightgreen)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![SQLite](https://img.shields.io/badge/database-SQLite-blue)
![Pytest](https://img.shields.io/badge/testing-Pytest-orange)

A Python-based trading journal and performance analytics
application designed to help traders record, manage,
evaluate, and analyze their trading activities.

The application uses SQLite for persistent data storage,
a modular Python architecture, and automated testing
with Pytest.

## Features

### Trade Management

- Add new trades
- View trading history
- Edit existing trades
- Delete trades
- Search trades by trading symbol
- Record buy and sell positions
- Automatic trade timestamps

### Trading Calculations

- Profit and loss calculation
- Risk-to-reward ratio
- Position quantity tracking
- Entry and exit price tracking
- Stop-loss and take-profit tracking

### Performance Analytics

- Total trades
- Winning and losing trades
- Breakeven trades
- Win rate
- Gross profit and loss
- Net profit
- Average win and loss
- Profit factor
- Trading expectancy
- Maximum drawdown
- Longest winning streak
- Longest losing streak
- Cumulative equity curve

### Data Management

- SQLite database integration
- Persistent trade storage
- CSV export functionality
- Parameterized SQL queries

## Technology Stack

- Python
- SQLite
- Pytest
- Git
- CSV
- Object-Oriented Programming

## Project Structure

```text
trading-journal/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── main.py
├── trade.py
├── calculator.py
├── database.py
├── analytics.py
├── exporter.py
├── requirements.txt
├── README.md
├── .gitignore
│
└── tests/
    ├── test_analytics.py
    ├── test_calculator.py
    ├── test_database.py
    ├── test_exporter.py
    ├── test_main.py
    └── test_trade.py
```

## Application Architecture

| Module | Responsibility |
|--------|----------------|
| main.py | Command-line interface and application workflow |
| trade.py | Trade model and object-oriented logic |
| calculator.py | Trading and risk calculations |
| database.py | SQLite storage and database operations |
| analytics.py | Trading performance statistics |
| exporter.py | CSV export functionality |
| tests/ | Automated software testing |

## Installation

Ensure Python is installed on your system.

Open a terminal inside the project directory.

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```cmd
.venv\Scripts\activate
```

Install the testing dependency:

```bash
python -m pip install pytest
```

## Running the Application

```bash
python main.py
```

The application provides the following menu:

```text
===== TRADING JOURNAL =====

1. Add trade
2. View trades
3. View performance
4. Delete trade
5. Edit trade
6. Search trades
7. Export trades
8. Exit
```

## Automated Testing

Run the complete test suite:

```bash
python -m pytest -v
```

Current test results:

| Test Module | Passing Tests |
|-------------|---------------|
| Analytics | 8 |
| Calculator | 6 |
| Database | 6 |
| CSV Exporter | 5 |
| Trade Model | 10 |
| Total | 35 |

All 35 implemented tests passed in the latest test run.

The test suite covers financial calculations, database
operations, trade objects, performance analytics,
CSV exports, and selected edge cases.

## Future Development

- Graphical user interface
- Interactive performance dashboard
- Equity curve visualization
- Trading session analytics
- Trading strategy classification
- Position sizing calculator
- Trading psychology journal
- Trade screenshot attachments
- REST API integration
- Broker and exchange integration
- Automated deployment (CD)
- Web-based trading dashboard

## Project Status

Active development.

The current version provides a functional command-line
trading journal with persistent storage, performance
analytics, CSV exports, and automated testing.

## Disclaimer

This application is designed for trade journaling and
performance analysis. It does not execute trades or
provide financial advice.