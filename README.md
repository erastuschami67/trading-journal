
# Trading Journal

![CI](https://github.com/erastuschami67/trading-journal/actions/workflows/ci.yml/badge.svg)
![Coverage](https://img.shields.io/badge/coverage-99.67%25-brightgreen)
![Tests](https://img.shields.io/badge/tests-95%20passed-brightgreen)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![SQLite](https://img.shields.io/badge/database-SQLite-blue)
![Pytest](https://img.shields.io/badge/testing-Pytest-orange)

## Overview

Trading Journal is a Python-based trade management and performance
analytics application designed to help traders record, manage,
evaluate, and analyze their trading activities.

The application provides a command-line interface and a REST API
built with FastAPI. It uses SQLite for persistent data storage,
a modular Python architecture, automated testing, and continuous
integration through GitHub Actions.

## Features

### Trade Management

- Add new trades.
- View trading history.
- Retrieve individual trades.
- Edit existing trades.
- Delete trades.
- Search trades by trading symbol.
- Record buy and sell positions.
- Automatic trade timestamps.

### Trading Calculations

- Profit and loss calculation.
- Risk-to-reward ratio.
- Position quantity tracking.
- Entry and exit price tracking.
- Stop-loss and take-profit tracking.

### Performance Analytics

- Total trades.
- Winning and losing trades.
- Breakeven trades.
- Win rate.
- Gross profit and loss.
- Net profit.
- Average win and loss.
- Profit factor.
- Trading expectancy.
- Maximum drawdown.
- Longest winning streak.
- Longest losing streak.
- Cumulative equity curve.
- Symbol-specific performance analytics.

### REST API

- Trade creation, retrieval, updating, and deletion.
- Performance summary endpoint.
- Advanced analytics endpoint.
- Equity curve endpoint.
- Symbol-specific analytics.
- Case-insensitive symbol analytics.
- Pydantic input validation.
- HTTP error handling.
- Application health monitoring.
- Interactive Swagger UI documentation.
- ReDoc API documentation.

### Data Management

- SQLite database integration.
- Persistent trade storage.
- CSV export functionality.
- Parameterized SQL queries.

### Software Quality

- Automated unit and API integration testing.
- Isolated test databases.
- Input validation and error handling.
- Regression and edge-case testing.
- Automated test coverage reporting.
- GitHub Actions continuous integration.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python 3.13 | Core programming language |
| FastAPI | REST API framework |
| Uvicorn | ASGI application server |
| Pydantic | Request data validation |
| SQLite | Persistent database storage |
| HTTPX2 | HTTP testing dependency |
| Pytest | Automated testing |
| Pytest-cov | Test coverage reporting |
| Git | Version control |
| GitHub Actions | Continuous integration |
| CSV | Trade data export |

## Dependencies

The project uses the following pinned dependencies:

| Dependency | Version |
|------------|---------|
| FastAPI | 0.170.3 |
| Uvicorn | 0.58.0 |
| Pydantic | 2.14.4 |
| HTTPX2 | 2.18.4 |
| Pytest | 9.2.0 |
| Pytest-cov | 7.1.0 |

## Project Structure

```text
trading-journal/
|
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|
|-- tests/
|   |-- test_analytics.py
|   |-- test_api.py
|   |-- test_calculator.py
|   |-- test_database.py
|   |-- test_exporter.py
|   |-- test_main.py
|   `-- test_trade.py
|
|-- analytics.py
|-- api.py
|-- calculator.py
|-- database.py
|-- exporter.py
|-- main.py
|-- trade.py
|-- requirements.txt
|-- README.md
`-- .gitignore
```

## Application Architecture

```text
Command-Line Interface       REST API
       main.py                api.py
           |                    |
           +---------+----------+
                     |
              Application Logic
                     |
       +-------------+-------------+
       |             |             |
    trade.py    calculator.py  analytics.py
       |                           |
       +-------------+-------------+
                     |
                database.py
                     |
                   SQLite

    exporter.py --> CSV Export
```

| Module | Responsibility |
|--------|----------------|
| main.py | Command-line interface and application workflow |
| api.py | REST API endpoints, request validation, and HTTP responses |
| trade.py | Trade model and object-oriented logic |
| calculator.py | Trading and risk calculations |
| database.py | SQLite storage and database operations |
| analytics.py | Trading performance statistics |
| exporter.py | CSV export functionality |
| tests/ | Automated unit and integration testing |
| ci.yml | GitHub Actions continuous integration |

## Installation

Ensure Python is installed on your system.

Clone the repository:

```bash
git clone https://github.com/erastuschami67/trading-journal.git
cd trading-journal
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```cmd
.venv\Scripts\activate
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Command-Line Application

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

## Running the REST API

Start the API development server:

```bash
python -m uvicorn api:app --reload
```

The API runs locally at:

http://127.0.0.1:8000

### Interactive API Documentation

FastAPI automatically generates interactive API documentation.

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Endpoints

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Application health check |

### Trade Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /trades | Retrieve all trades |
| GET | /trades/{trade_id} | Retrieve a specific trade |
| POST | /trades | Create a new trade |
| PUT | /trades/{trade_id} | Update an existing trade |
| DELETE | /trades/{trade_id} | Delete a trade |

### Performance Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /analytics/summary | Retrieve overall performance statistics |
| GET | /analytics/advanced | Retrieve drawdown, equity curve, and trading streaks |
| GET | /analytics/equity-curve | Retrieve cumulative profit and loss |
| GET | /analytics/symbol/{symbol} | Retrieve symbol-specific performance |

## API Usage Examples

### Health Check

Request:

```http
GET /health
```

Response:

```json
{
    "status": "healthy"
}
```

### Create a Trade

Send a POST request to `/trades` with the following JSON body:

```json
{
    "symbol": "ETHUSDT",
    "direction": "buy",
    "entry": 2600,
    "stop_loss": 2590,
    "take_profit": 2640,
    "quantity": 2,
    "exit_price": 2630
}
```

Example response:

```json
{
    "message": "Trade created successfully.",
    "symbol": "ETHUSDT",
    "direction": "buy",
    "profit_loss": 60,
    "risk_reward": 4
}
```

### Performance Summary

Request:

```http
GET /analytics/summary
```

Example response:

```json
{
    "total_trades": 3,
    "winning_trades": 3,
    "losing_trades": 0,
    "breakeven_trades": 0,
    "win_rate": 100,
    "gross_profit": 115,
    "gross_loss": 0,
    "net_profit": 115,
    "average_win": 38.333333333333336,
    "average_loss": 0,
    "profit_factor": null,
    "expectancy": 38.333333333333336
}
```

Profit factor is returned as null when gross loss is zero.

### Advanced Analytics

Request:

```http
GET /analytics/advanced
```

Example response:

```json
{
    "equity_curve": [0, 15, 55, 115],
    "max_drawdown": 0,
    "longest_winning_streak": 3,
    "longest_losing_streak": 0
}
```

### Equity Curve

Request:

```http
GET /analytics/equity-curve
```

Example response:

```json
{
    "equity_curve": [0, 15, 55, 115]
}
```

The equity curve represents cumulative trade profit and loss,
starting from zero rather than the initial account balance.

### Symbol-Specific Analytics

Request:

```http
GET /analytics/symbol/XAUUSD
```

Example response:

```json
{
    "symbol": "XAUUSD",
    "total_trades": 1,
    "winning_trades": 1,
    "losing_trades": 0,
    "breakeven_trades": 0,
    "win_rate": 100,
    "gross_profit": 15,
    "gross_loss": 0,
    "net_profit": 15,
    "average_win": 15,
    "average_loss": 0,
    "profit_factor": null,
    "expectancy": 15
}
```

Symbol matching is case-insensitive.

All analytics responses above use illustrative trade data
and do not represent actual trading performance.

## Input Validation and Error Handling

The API uses Pydantic models to validate incoming trade data.

Validation includes:

- Non-empty trading symbols.
- Valid buy or sell directions.
- Positive numerical values.
- Correct stop-loss and take-profit positioning.
- Rejection of invalid trade quantities.

### HTTP Response Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Successful request |
| 201 | Trade created successfully |
| 404 | Trade not found |
| 422 | Invalid request data |

## Automated Testing

The project includes 95 automated tests covering financial
calculations, database operations, trade models, performance
analytics, CSV exports, command-line workflows, REST API
operations, input validation, and edge cases.

Run the complete test suite:

```bash
python -m pytest -v
```

Run the API test suite:

```bash
python -m pytest tests/test_api.py -v
```

Collect all available tests:

```bash
python -m pytest --collect-only -q
```

### Test Distribution

| Test Module | Passing Tests |
|-------------|--------------:|
| Analytics | 8 |
| REST API | 24 |
| Calculator | 6 |
| Database | 6 |
| CSV Exporter | 5 |
| Command-Line Interface | 36 |
| Trade Model | 10 |
| Total | 95 |

### Test Coverage

Run the complete test suite with coverage:

```bash
python -m pytest --cov=. --cov-report=term-missing --cov-fail-under=95
```

Latest local test results:

| Metric | Result |
|--------|--------|
| Total tests | 95 |
| Passing tests | 95 |
| Failed tests | 0 |
| Reported test coverage | 99.67% |
| Required minimum coverage | 95% |
| Coverage requirement | Passed |

The reported coverage includes the files measured by the
current coverage command, including test modules.

## Continuous Integration

The project includes a GitHub Actions workflow located at:

```text
.github/workflows/ci.yml
```

Continuous integration supports automated testing and helps
detect regressions during ongoing development.

## Future Development

- [ ] Graphical user interface.
- [ ] Interactive performance dashboard.
- [ ] Equity curve visualization.
- [ ] Trading session analytics.
- [ ] Trading strategy classification.
- [ ] Position sizing calculator.
- [ ] Trading psychology journal.
- [ ] Trade screenshot attachments.
- [ ] Broker and exchange integration.
- [ ] User authentication and authorization.
- [ ] Automated deployment (CD).
- [ ] Web-based trading dashboard.

## Project Status

Active development.

The current version provides a functional command-line
trading journal and REST API with persistent SQLite storage,
trade management, advanced performance analytics, CSV exports,
input validation, and automated testing.

The project currently includes 95 passing automated tests,
including 24 dedicated API tests, with reported test coverage
of 99.67%.

## Disclaimer

This application is designed for trade journaling and
performance analysis. It does not execute trades or
provide financial advice.
