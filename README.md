# Trading Journal

![CI](https://github.com/erastuschami67/trading-journal/actions/workflows/ci.yml/badge.svg)
![Coverage](https://img.shields.io/badge/coverage-96.15%25-brightgreen)
![Tests](https://img.shields.io/badge/tests-231%20passed-brightgreen)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![React](https://img.shields.io/badge/frontend-React-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-blue)
![SQLite](https://img.shields.io/badge/database-SQLite-blue)
![Pytest](https://img.shields.io/badge/testing-Pytest-orange)

## Overview

Trading Journal is a full-stack trade management, risk calculation,
and performance analytics application designed to help traders
record, manage, evaluate, and analyze their trading activities.

The application combines a React and TypeScript frontend,
a FastAPI REST API, persistent SQLite storage, and a legacy
Python command-line interface.

It supports user authentication, account-specific trade management,
interactive performance dashboards, advanced analytics,
risk-based position sizing, and CSV trade history exports.

## Features

### Performance Dashboard

- Total recorded trades.
- Net profit and loss.
- Win rate.
- Profit factor.
- Interactive equity curve.
- Recent trading activity.
- API connection status.

### Trade Management

- Create, retrieve, update, and delete trades.
- Record buy and sell positions.
- Search trades by trading symbol.
- Filter by direction and trading result.
- Track entry, exit, stop-loss, and take-profit prices.
- Calculate profit and loss automatically.
- Calculate risk-to-reward ratios.
- Automatic trade timestamps.
- Account-specific trading history.

### Advanced Performance Analytics

- Winning, losing, and breakeven trades.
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

### Risk and Position Size Calculator

- Account balance and risk percentage inputs.
- Buy and sell position calculations.
- Risk amount calculation.
- Stop-loss and target price distances.
- Risk-based position sizing.
- Position notional value.
- Risk-to-reward ratio.
- Estimated potential profit and loss.
- Visual risk and reward comparison.
- Input validation and error handling.

Position sizes are expressed in asset units rather than
broker-specific lots.

Margin, leverage, commissions, slippage, and contract
multipliers are not currently calculated.

### CSV Trade Export

- Export complete account-specific trade history.
- Export filtered trading records.
- Download CSV files directly from the frontend.
- Preserve trade values and recorded timestamps.
- CSV endpoint integration.
- Legacy command-line CSV export.

### User Authentication

- User account registration.
- Username and email validation.
- Argon2id password hashing.
- Database-backed session management.
- Session token hashing.
- HTTP-only session cookies.
- Session expiration.
- Session restoration after browser refresh.
- Logout and session revocation.
- Protected trade and analytics endpoints.
- Account-specific trade ownership.
- Cross-account access restrictions.
- CSRF protection for applicable requests.
- Explicit CORS configuration.
- Frontend authentication and session error handling.

### Software Quality

- Automated unit and integration testing.
- Isolated temporary test databases.
- API access-control tests.
- Authentication and session tests.
- Trade ownership tests.
- Database migration tests.
- Regression and edge-case testing.
- Automated coverage reporting.
- GitHub Actions continuous integration.
- TypeScript compilation and production builds.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python 3.13 | Backend programming language |
| FastAPI | REST API framework |
| Uvicorn | ASGI application server |
| Pydantic | Request validation |
| SQLite | Persistent database storage |
| Argon2-cffi | Password hashing |
| Email-validator | Email address validation |
| React | Frontend framework |
| TypeScript | Typed frontend development |
| Vite | Frontend development and build tooling |
| Tailwind CSS | User interface styling |
| Recharts | Interactive data visualization |
| Lucide React | Interface icons |
| Pytest | Automated testing |
| Pytest-cov | Test coverage reporting |
| Git | Version control |
| GitHub Actions | Continuous integration |

Backend dependency versions are pinned in `requirements.txt`.

Frontend dependencies are defined in `frontend/package.json`
and its corresponding lockfile.

## Project Structure

```text
trading-journal/
|
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|
|-- frontend/
|   |-- src/
|   |   |-- App.tsx
|   |   |-- AuthPage.tsx
|   |   |-- Analytics.tsx
|   |   |-- TradeJournal.tsx
|   |   |-- RiskCalculator.tsx
|   |   |-- api.ts
|   |   |-- App.css
|   |   |-- index.css
|   |   `-- main.tsx
|   |
|   |-- package.json
|   `-- vite.config.ts
|
|-- tests/
|   |-- test_analytics.py
|   |-- test_api.py
|   |-- test_api_security.py
|   |-- test_auth.py
|   |-- test_auth_api.py
|   |-- test_calculator.py
|   |-- test_calculator_api.py
|   |-- test_claim_legacy_trades.py
|   |-- test_csv_download.py
|   |-- test_database.py
|   |-- test_export_api.py
|   |-- test_exporter.py
|   |-- test_main.py
|   |-- test_position_size.py
|   |-- test_sessions.py
|   |-- test_trade.py
|   `-- test_trade_ownership.py
|
|-- analytics.py
|-- api.py
|-- auth.py
|-- auth_api.py
|-- calculator.py
|-- claim_legacy_trades.py
|-- database.py
|-- exporter.py
|-- main.py
|-- sessions.py
|-- trade.py
|-- requirements.txt
|-- README.md
`-- .gitignore
```

## Application Architecture

```text
React + TypeScript Frontend
           |
           |
      Vite API Proxy
           |
           v
      FastAPI REST API
           |
   Authentication and
   Authorization Layer
           |
           v
      Application Logic
           |
 +---------+----------+-----------+
 |         |          |           |
 Trades  Analytics  Calculator  CSV Export
 |         |                      |
 +---------+----------------------+
           |
      Persistence Layer
           |
         SQLite
           |
   +-------+-------+
   |       |       |
 Users   Trades  Sessions


 Legacy CLI ----------> Unassigned Trades

 Migration Utility ---> Explicit Trade Ownership
```

The position size calculator is a stateless endpoint.

Authenticated trade and analytics requests are scoped to
the current user through the server-side session.

The legacy command-line application operates on unassigned
trades and does not provide access to authenticated users'
private trading records.

## Core Modules

| Module | Responsibility |
|--------|----------------|
| api.py | Application configuration and REST endpoints |
| auth.py | Account registration and password verification |
| auth_api.py | Authentication endpoints and request authorization |
| sessions.py | Session creation, validation, expiration, and revocation |
| database.py | SQLite storage and trade ownership |
| trade.py | Trade model and financial calculations |
| calculator.py | Risk and position size calculations |
| analytics.py | Trading performance statistics |
| exporter.py | CSV file generation |
| claim_legacy_trades.py | Explicit historical trade migration |
| main.py | Legacy command-line application |
| frontend/ | React web application |
| tests/ | Unit and integration testing |

## Installation

### Prerequisites

- Python 3.13
- Node.js 26.15.1 and npm
- Git

Clone the repository:

```bash
git clone https://github.com/erastuschami67/trading-journal.git
cd trading-journal
```

The repository may require authorized GitHub access.

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install backend dependencies:

```bash
python -m pip install -r requirements.txt
```

Install frontend dependencies:

```bash
cd frontend
npm ci
cd ..
```

## Running the Application Locally

The backend and frontend should run in separate terminals.

### Terminal 1: Backend

On Windows PowerShell:

```powershell
$env:TRADING_JOURNAL_LOCAL_DEV = "1"

python -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

On Linux or macOS:

```bash
TRADING_JOURNAL_LOCAL_DEV=1 python -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

The backend runs at:

http://127.0.0.1:8000

The local development setting allows authentication to work
over loopback HTTP.

Do not enable this setting in a public production deployment.

### Terminal 2: Frontend

```bash
cd frontend
npm run dev
```

Open the application at:

http://127.0.0.1:5173

The Vite development proxy forwards `/api` requests to the
local FastAPI backend.

Use the same loopback hostname consistently when testing
authentication and browser sessions.

### Creating an Account

1. Open the web application.
2. Select Register.
3. Enter a username and email address.
4. Create a password of at least 15 characters.
5. Submit the registration form.
6. Sign in using the registered credentials.

New accounts start with an empty trading journal.

Existing unassigned records are not automatically transferred
to newly registered accounts.

## Running the Legacy CLI

From the project root:

```bash
python main.py
```

Available operations:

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

The legacy CLI operates on unassigned trade records.

## REST API Documentation

FastAPI provides interactive documentation at:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

Protected endpoints require a valid authenticated session.

## API Endpoints

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | / | API information |
| GET | /health | Application health check |

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /auth/register | Register a user |
| POST | /auth/login | Authenticate and create a session |
| GET | /auth/me | Retrieve the authenticated account |
| POST | /auth/logout | Revoke the current session |

### Trade Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /trades | Retrieve the current user's trades |
| GET | /trades/{trade_id} | Retrieve an owned trade |
| POST | /trades | Create a trade |
| PUT | /trades/{trade_id} | Update an owned trade |
| DELETE | /trades/{trade_id} | Delete an owned trade |

### CSV Export

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /trades/export | Export all owned trades |
| POST | /trades/export | Export selected owned trades |

### Performance Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /analytics/summary | Performance statistics |
| GET | /analytics/advanced | Advanced trading analytics |
| GET | /analytics/equity-curve | Cumulative profit and loss |
| GET | /analytics/symbol/{symbol} | Symbol-specific analytics |

### Risk Calculator

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /calculator/position-size | Calculate risk and position size |

## Authentication and API Access

The application uses server-managed sessions rather than
storing authentication tokens in browser local storage.

Successful login establishes an HTTP-only session cookie.

Protected endpoints validate the session before returning
account-specific information.

For applicable state-changing requests, API clients must
include the following CSRF protection header:

```http
X-CSRF-Protection: 1
```

The request origin must also satisfy the configured origin
policy when an Origin header is supplied.

The React frontend handles these request requirements
automatically.

Application sessions currently have an eight-hour lifetime.

## API Usage Examples

### Health Check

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

Authenticated request:

```http
POST /trades
```

Request body:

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

### Position Size Calculator

```http
POST /calculator/position-size
```

Request body:

```json
{
    "account_balance": 1000,
    "risk_percentage": 1,
    "entry": 2500,
    "stop_loss": 2490,
    "take_profit": 2530,
    "direction": "buy"
}
```

Example calculated metrics:

| Metric | Value |
|--------|-------|
| Risk amount | 10 |
| Position size | 1 asset unit |
| Potential profit | 30 |
| Potential loss | 10 |
| Risk-to-reward ratio | 1:3 |

These calculations exclude trading fees, margin,
leverage, slippage, and broker-specific contract sizes.

### Advanced Analytics

Authenticated request:

```http
GET /analytics/advanced
```

Example response:

```json
{
    "equity_curve": [0, 15, 55, 115, 65],
    "max_drawdown": 50,
    "longest_winning_streak": 3,
    "longest_losing_streak": 1
}
```

The equity curve represents cumulative trade profit
and loss, starting from zero rather than the initial
account balance.

The API returns a null profit factor when gross loss
is zero and gross profit is positive.

All example trade values are illustrative and do not
represent promised trading results.

## Historical Trade Migration

The database preserves existing legacy trade records
when introducing user accounts.

Legacy records remain unassigned until explicitly
associated with an existing account.

The migration utility supports a read-only preview mode.

Example:

```bash
python claim_legacy_trades.py --username example_user --trade-ids 1 2
```

Review the output and create a verified database backup
before applying the migration.

To apply the migration:

```bash
python claim_legacy_trades.py --username example_user --trade-ids 1 2 --apply
```

The migration utility:

- Requires explicit trade IDs.
- Verifies the destination account.
- Rejects records owned by another account.
- Preserves existing trade values and IDs.
- Uses an atomic database transaction.
- Supports repeated execution without duplication.
- Does not expose migration functionality through the API.

Only migrate records that are authorized to belong to
the selected account.

Keep database files and backups private and outside
version control.

## Input Validation and Error Handling

Request validation includes:

- Non-empty trading symbols.
- Valid buy and sell directions.
- Positive and finite numerical values.
- Correct stop-loss and take-profit positioning.
- Valid trade quantities.
- Username and email validation.
- Password length validation.
- Position sizing input validation.
- Authenticated trade ownership checks.

### HTTP Response Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Successful request |
| 201 | Resource created successfully |
| 204 | Successful request without response body |
| 401 | Authentication required or invalid credentials |
| 403 | Forbidden request |
| 404 | Resource not found |
| 409 | Resource conflict |
| 422 | Invalid request data |

## Automated Testing

The project currently has 231 passing automated Python tests.

Test coverage areas include:

- Trade models and financial calculations.
- Database operations.
- Performance analytics.
- Position size calculations.
- CSV file generation and downloads.
- Command-line workflows.
- REST API operations.
- User registration and authentication.
- Password hashing and verification.
- Session management.
- CSRF and CORS request handling.
- Cross-account access restrictions.
- Legacy trade ownership migration.
- Regression and edge-case scenarios.

Run the complete test suite:

```bash
python -m pytest -v
```

Collect available tests:

```bash
python -m pytest --collect-only -q
```

Run the authentication tests:

```bash
python -m pytest tests/test_auth.py tests/test_auth_api.py tests/test_sessions.py -v
```

Run access-control tests:

```bash
python -m pytest tests/test_api_security.py tests/test_trade_ownership.py -v
```

Run migration tests:

```bash
python -m pytest tests/test_claim_legacy_trades.py -v
```

### Latest Local Test Results

| Metric | Result |
|--------|--------|
| Total tests | 231 |
| Passing tests | 231 |
| Failed tests | 0 |
| Test pass rate | 100% |
| Frontend production build | Passed |
| Backend application coverage | 96.15% |

### Test Coverage

Run the complete suite with coverage reporting:

```bash
python -m pytest --cov=main --cov=database --cov=analytics --cov=calculator --cov=exporter --cov=trade --cov=api --cov=auth --cov=auth_api --cov=sessions --cov=claim_legacy_trades --cov-report=term-missing --cov-fail-under=95
```

Coverage measures all 11 backend application modules,
excluding automated test files.

### Frontend Production Build

```bash
cd frontend
npm run build
```

The production build verifies TypeScript compilation
and generates frontend assets in `frontend/dist`.

A successful frontend build does not constitute a
production security audit.

## Continuous Integration

GitHub Actions configuration:

```text
.github/workflows/ci.yml
```

Continuous integration runs two independent validation jobs:

### Backend CI

- Python 3.13 environment.
- Clean dependency installation.
- Dependency consistency verification.
- Automated Python tests.
- Coverage measurement across all 11 application modules.
- Minimum coverage requirement of 95%.

### Frontend CI

- Node.js 26.15.1 environment.
- Reproducible npm installation from package-lock.json.
- npm dependency caching.
- ESLint validation.
- TypeScript compilation.
- Vite production build.

Both jobs run on Ubuntu GitHub-hosted runners.

The workflow runs on pull requests to main, pushes to main,
and manual workflow dispatch.

## Security and Deployment Status

Authentication and account isolation have been implemented
and tested in a local development environment.

Production deployment requires additional configuration,
security hardening, and review.

Outstanding considerations include:

- HTTPS and secure reverse proxy configuration.
- Production origin configuration.
- Login and registration rate limiting.
- Email ownership verification.
- Password recovery.
- Compromised password screening.
- Security logging and monitoring.
- Database backup and recovery procedures.
- Production deployment security review.

Do not expose the local development server to the
public internet.

Never commit database files, database backups, real
credentials, session tokens, or private configuration.

## Development Roadmap

### Implemented

- [x] Command-line trading journal.
- [x] SQLite persistence.
- [x] REST API.
- [x] Web-based trading dashboard.
- [x] Trade management interface.
- [x] Advanced performance analytics.
- [x] Equity curve visualization.
- [x] Risk and position size calculator.
- [x] CSV trade history export.
- [x] User registration and authentication.
- [x] Session management.
- [x] Account-specific trade ownership.
- [x] Historical trade migration.
- [x] Automated testing and continuous integration.

### Planned

- [ ] Trading session analytics.
- [ ] Trading strategy classification.
- [ ] Trading psychology journal.
- [ ] Trade notes and tagging.
- [ ] Trade screenshot attachments.
- [ ] Trading calendar and date filters.
- [ ] Broker and exchange integration.
- [ ] Account settings and password recovery.
- [ ] Authentication security hardening.
- [ ] Automated deployment.
- [ ] Production hosting.

## Project Status

Active development.

The current application provides an authenticated
full-stack trading journal with persistent storage,
trade management, interactive performance visualization,
advanced analytics, risk calculations, and CSV exports.

The latest local verification includes 231 passing
automated Python tests and a successful frontend
production build.

## Disclaimer

This application is designed for trade journaling,
risk calculation, and performance analysis.

It does not execute trades, guarantee trading profits,
or provide personalized financial advice.