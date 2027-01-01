# Trading Journal

![CI](https://github.com/erastuschami67/trading-journal/actions/workflows/ci.yml/badge.svg)
![Coverage](https://img.shields.io/badge/coverage-96.64%25-brightgreen)
![Tests](https://img.shields.io/badge/tests-455%20passed-brightgreen)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![React](https://img.shields.io/badge/frontend-React-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-blue)
![SQLite](https://img.shields.io/badge/database-SQLite-blue)
![PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-4169E1)
![Pytest](https://img.shields.io/badge/testing-Pytest-orange)

## Live Demo

[Open Trading Journal](https://trading-journal-nat3.onrender.com/)

The application is publicly hosted on Render with
persistent Neon PostgreSQL database storage.

This deployment is a portfolio demonstration.
Use fictional trading data while production security
review remains ongoing.

The free hosting instance may require time to start
after periods of inactivity.

## Overview

Trading Journal is a full-stack trade management, risk calculation,
and performance analytics application designed to help traders
record, manage, evaluate, and analyze their trading activities.

The application combines a React and TypeScript frontend,
a FastAPI REST API, SQLite and PostgreSQL storage, and a legacy
Python command-line interface.

It supports user authentication, account-specific trade management,
interactive performance dashboards, advanced analytics,
risk-based position sizing, and CSV trade history exports.

## Application Showcase

The screenshots below represent the earlier application design.
The enhanced journaling features have been verified locally
and may not yet be available in the public deployment.

The following screenshots demonstrate the application using
fictional trading data and a dedicated demonstration account.

### Performance Dashboard

![Trading Journal performance dashboard](docs/screenshots/dashboard.png)

The dashboard provides an overview of trading performance,
including net profit and loss, win rate, profit factor,
cumulative equity and recent trading activity.

<details>
<summary>View additional application screenshots</summary>

### Trade Journal

![Trade management and history](docs/screenshots/trade-journal.png)

Record, manage, search, filter and export account-specific
trading records.

### Advanced Analytics

![Advanced trading performance analytics](docs/screenshots/analytics.png)

Evaluate drawdown, win and loss distribution, trading expectancy,
symbol-specific performance and individual trade profitability.

### Risk Calculator

![Risk and position size calculator](docs/screenshots/risk-calculator.png)

Calculate position size, planned risk, potential returns and
risk-to-reward ratios using illustrative trade parameters.

### Authentication

![Trading Journal authentication interface](docs/screenshots/authentication.png)

Account registration and sign-in provide access to
account-specific trading records.

</details>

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
- Search trades by trading symbol or setup tag.
- Filter by direction, result, strategy, timeframe, trading session, and plan adherence.
- Track entry, exit, stop-loss, and take-profit prices.
- Calculate profit and loss automatically.
- Calculate risk-to-reward ratios.
- Automatic trade timestamps.
- Account-specific trading history.

### Enhanced Trade Journaling

- Trading strategy classification.
- Trade timeframe and session recording.
- Custom setup tags.
- Trading plan adherence tracking.
- Detailed trade notes.
- Dedicated journal details viewer.
- Editable journal metadata.
- Backward-compatible SQLite and PostgreSQL migrations.
- Account-specific journal data.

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
- Preserve trade values, timestamps, and journal metadata.
- CSV endpoint integration.
- Legacy command-line CSV export.

### User Authentication

- User account registration.
- Username and email validation.
- Argon2id password hashing.
- Database-backed session management.
- Session token hashing.
- HTTP-only session cookies.
- Eight-hour absolute session expiration.
- Thirty-minute inactivity timeout.
- Automatic cleanup of expired sessions.
- Database-backed login and registration rate limiting.
- Sign out of all devices.
- HTTP security response headers.
- Authentication request size and content type validation.
- Strict authentication field validation.
- Structured authentication event logging.
- Explicit production configuration validation.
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
| SQLite | Local persistent database storage |
| PostgreSQL | Relational database storage |
| Psycopg | PostgreSQL database driver |
| Certifi | Trusted TLS certificate bundle |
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
| Docker | Containerization |
| Docker Compose | Multi-container orchestration |
| Nginx | Frontend hosting and reverse proxy |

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
|-- Dockerfile
|-- Dockerfile.render
|-- Dockerfile.render.dockerignore
|-- .dockerignore
|-- compose.yaml
|
|-- scripts/
|   |-- docker_smoke.py
|   `-- render_smoke.py
|
|-- frontend/
|   |-- Dockerfile
|   |-- .dockerignore
|   |-- nginx.conf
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
|   |-- test_auth_concurrency.py
|   |-- test_auth_api.py
|   |-- test_auth_events.py
|   |-- test_production_config.py
|   |-- test_rate_limiter.py
|   |-- test_rate_limit_api.py
|   |-- test_request_limits.py
|   |-- test_calculator.py
|   |-- test_calculator_api.py
|   |-- test_cloud_app.py
|   |-- test_claim_legacy_trades.py
|   |-- test_csv_download.py
|   |-- test_database.py
|   |-- test_database_configuration.py
|   |-- test_postgres_api.py
|   |-- test_postgres_rate_limiter.py
|   |-- test_postgres_sessions.py
|   |-- test_postgres_trades.py
|   |-- test_postgres_users.py
|   |-- test_export_api.py
|   |-- test_exporter.py
|   |-- test_main.py
|   |-- test_position_size.py
|   |-- test_sessions.py
|   |-- test_journal_fields.py
|   |-- test_trade_journal_schema.py
|   |-- test_postgres_journal_schema.py
|   |-- test_trade.py
|   `-- test_trade_ownership.py
|
|-- analytics.py
|-- api.py
|-- auth.py
|-- auth_api.py
|-- auth_events.py
|-- production_config.py
|-- rate_limiter.py
|-- request_limits.py
|-- calculator.py
|-- claim_legacy_trades.py
|-- cloud_app.py
|-- database.py
|-- postgres_database.py
|-- postgres_schema.py
|-- postgres_trades.py
|-- postgres_users.py
|-- postgres_sessions.py
|-- postgres_rate_limiter.py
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
   SQLite / PostgreSQL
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
| cloud_app.py | Combined frontend and API cloud gateway |
| auth.py | Account registration and password verification |
| auth_api.py | Authentication endpoints and request authorization |
| sessions.py | Session creation, validation, expiration, and revocation |
| auth_events.py | Privacy-conscious authentication event logging |
| rate_limiter.py | Persistent authentication request throttling |
| request_limits.py | Authentication payload size and content type protection |
| production_config.py | Environment and HTTPS origin validation |
| database.py | Dual-database routing and trade ownership |
| postgres_database.py | Secure PostgreSQL connection management |
| postgres_schema.py | PostgreSQL schema and index initialization |
| postgres_trades.py | PostgreSQL trade storage and retrieval |
| postgres_users.py | PostgreSQL user account storage |
| postgres_sessions.py | PostgreSQL session management |
| postgres_rate_limiter.py | Atomic PostgreSQL authentication throttling |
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

## Running with Docker

The application supports containerized local development
using Docker Compose.

### Architecture

Browser -> React and Nginx -> FastAPI -> SQLite volume

### Prerequisites

- Docker Engine or Docker Desktop.
- Docker Compose.
- WSL 2 and virtualization for the Windows WSL backend.

### Build and Start

From the repository root:

~~~bash
docker compose up -d --build --wait
~~~

Open http://127.0.0.1:5173 in your browser.

Stop any existing Vite server using port 5173 before starting.

### Container Status

~~~bash
docker compose ps
~~~

The API health endpoint is available at:

http://127.0.0.1:5173/api/health

### Persistent Database

The containerized SQLite database is stored at:

    /data/trading_journal.db

The database is maintained in the named volume:

    trading-journal_journal_data

The database path is configurable through
TRADING_JOURNAL_DATABASE_PATH.

Docker storage is separate from the original Windows database.

To stop and restart the containers without deleting data:

~~~bash
docker compose down
docker compose up -d --wait
~~~

Do not remove the database volume unless data deletion
is intentional. Persistent volumes are not backups.

### Container Logs

~~~bash
docker compose logs backend
docker compose logs frontend
~~~

### Container Security

- Non-root backend and frontend containers.
- Backend port is not published to the host.
- Frontend is bound to localhost.
- Linux capabilities are dropped.
- Privilege escalation is restricted.
- Frontend security headers and CSP.
- Restricted Docker build contexts.
- Explicit trusted reverse proxy configuration.

This configuration is intended for local development.
Production HTTPS, HSTS, proxy configuration, and
infrastructure security remain deployment requirements.

### Docker Integration Testing

Stop the regular stack without deleting its volume.

~~~bash
docker compose down
python scripts/docker_smoke.py
~~~

The smoke-test script creates an isolated Docker project
and verifies:

- Container builds and health checks.
- Frontend security headers.
- Reverse proxy connectivity.
- Non-root container execution.
- Authentication and access restrictions.
- Trade management and analytics.
- CSV export.
- Persistent database storage.
- Session revocation.
- Authentication event logging.

The script removes only its disposable testing environment.

Restart the regular application:

~~~bash
docker compose up -d --wait
~~~

## PostgreSQL Database Support

The application supports SQLite and PostgreSQL.

SQLite remains the default for local development and the
existing Docker Compose environment.

PostgreSQL is selected when the application environment variable
`TRADING_JOURNAL_DATABASE_URL` is configured.

### PostgreSQL Features

- Idempotent database schema initialization.
- Case-insensitive account uniqueness.
- Account-scoped trade operations.
- Persistent authentication sessions.
- Atomic authentication rate limiting.
- PostgreSQL advisory transaction locks.
- TLS certificate and hostname verification.
- SCRAM channel binding for remote connections.
- Certificate verification using Certifi.

### Local PostgreSQL Integration Testing

Start a disposable PostgreSQL 17 test container:

~~~powershell
docker run --rm -d --name trading-journal-postgres-test -e POSTGRES_USER=journal_test -e POSTGRES_PASSWORD=local_test_only_password -e POSTGRES_DB=journal_test -p 127.0.0.1:55432:5432 postgres:17
~~~

Configure the test environment:

~~~powershell
$env:TRADING_JOURNAL_TEST_POSTGRES_URL="postgresql://journal_test:local_test_only_password@127.0.0.1:55432/journal_test?sslmode=disable"
~~~

Run the complete test suite:

~~~powershell
python -m pytest -v
~~~

The PostgreSQL tests use a dedicated local test database.
They are skipped if the PostgreSQL test URL is not configured.

The local test credentials are not intended for production.

### Cloud Database Configuration

The application has been tested with a secure Neon PostgreSQL
connection.

For cloud deployment, configure the database connection URL
through the hosting provider's secret environment variables.

Never commit database URLs, passwords, or private database
files to version control.

Remote PostgreSQL connections require TLS certificate verification
and channel binding.

Existing SQLite data is not automatically migrated to PostgreSQL.

Public application hosting and database restart persistence have been verified. Further production security review remains planned.

## Render Cloud Deployment

The application provides a dedicated production Docker image
for deploying React and FastAPI through a single web service.

The existing Docker Compose environment remains available
for local development.

### Cloud Architecture

~~~text
Browser
   |
 HTTPS
   |
Render Web Service
   |
Cloud Application Gateway
   |
   |-- React frontend
   |
   |-- FastAPI backend
          |
       TLS connection
          |
       Neon PostgreSQL
~~~

### Production Container

- Dockerfile.render.
- Dockerfile.render.dockerignore.
- Multi-stage Node.js and Python build.
- Compiled frontend assets served by the cloud gateway.
- Non-root application runtime.
- Single Uvicorn worker.
- Dynamic PORT configuration.
- Two concurrent password operations per process.
- PostgreSQL-backed production storage.

### Local Deployment Image Testing

Build the combined image:

~~~bash
docker build -f Dockerfile.render -t trading-journal-render:dev .
~~~

Start an isolated development container:

~~~bash
docker run --rm -d --name trading-journal-render-test -p 127.0.0.1:8000:10000 -e TRADING_JOURNAL_ENV=development -e TRADING_JOURNAL_LOCAL_DEV=1 trading-journal-render:dev
~~~

Open:

- Frontend: http://127.0.0.1:8000
- Health endpoint: http://127.0.0.1:8000/api/health

Stop the container after testing:

~~~bash
docker stop trading-journal-render-test
~~~

The temporary container uses disposable SQLite storage.
It does not access or migrate the existing local database.

### Automated Deployment Container Testing

~~~bash
python scripts/render_smoke.py
~~~

The smoke test builds the deployment image, starts an
isolated container, validates application functionality,
and removes temporary test containers.

Port 8000 must be available before running this script.

### Render Web Service Configuration

| Setting | Value |
|---------|-------|
| Branch | main |
| Runtime | Docker |
| Root directory | Repository root |
| Dockerfile path | ./Dockerfile.render |
| Docker build context | Repository root |
| Region | Frankfurt, if available |
| Instance type | Free, subject to eligibility |
| Container port | 10000 by default |
| Health check path | /api/health |

### Production Environment Variables

| Variable | Value |
|----------|-------|
| TRADING_JOURNAL_ENV | production |
| TRADING_JOURNAL_LOCAL_DEV | 0 |
| TRADING_JOURNAL_DATABASE_URL | Secret Neon PostgreSQL URL |
| TRADING_JOURNAL_ORIGIN | Canonical HTTPS origin, if explicitly configured |

Render's RENDER_EXTERNAL_URL can provide the application
origin when an explicit origin is not configured.

Production startup is rejected without PostgreSQL configuration.
Remote PostgreSQL connections require TLS certificate
verification and channel binding.

Never commit database URLs, passwords, session tokens,
or other credentials.

The health endpoint verifies application responsiveness.
Database connectivity is checked during application startup,
but is not queried on every health check.

### Deployment Limitations

- Free hosting is subject to eligibility and usage limits.
- Free web services may sleep after inactivity.
- Container storage is not persistent production storage.
- PostgreSQL provides persistent production storage.
- Existing SQLite records are not automatically migrated.
- Forwarded proxy headers are not trusted.
- Users behind a shared hosting proxy may share IP-based rate limits.
- Hosting resource usage and proxy behavior require verification.
- Live resource consumption, session cookie verification, and additional security testing remain necessary.
- Production security review, monitoring, and backup verification remain necessary.

The deployment image has passed local smoke testing
and been successfully deployed to Render.

### Live Deployment Verification

| Validation | Result |
|------------|--------|
| Public HTTPS accessibility | Passed |
| Application health endpoint | Passed |
| Registration and authentication | Passed |
| Trade creation and retrieval | Passed |
| Dashboard analytics | Passed |
| PostgreSQL persistence across service restarts | Passed |
| Production HTTP security headers | Passed |
| Unauthenticated trade access protection | Passed |
| Production API documentation disabled | Passed |

The demo is available at:

https://trading-journal-nat3.onrender.com/

These checks do not constitute a comprehensive
production security audit.

## REST API Documentation

In development mode, FastAPI provides interactive documentation at:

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
| POST | /auth/logout-all | Revoke all sessions for the authenticated account |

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

Application sessions have an eight-hour absolute lifetime
and a thirty-minute inactivity timeout.

Successful authenticated requests refresh the inactivity
timestamp without extending the absolute session lifetime.

Users can revoke either their current session or all
existing sessions associated with their account.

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

### Optional Journal Metadata

Trade creation and update endpoints support the following fields:

| Field | Type | Limit |
|-------|------|-------|
| strategy | String or null | 120 characters |
| timeframe | String or null | 32 characters |
| trading_session | String or null | 40 characters |
| setup_tags | Array of strings | 20 tags, 40 characters each |
| plan_followed | String or null | yes, no, partial |
| notes | String or null | 4000 characters |

Existing trades remain compatible with the enhanced journal.
Omitted metadata fields are preserved during updates.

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
| 413 | Request body exceeds the configured size limit |
| 415 | Unsupported request content type |
| 422 | Invalid request data |
| 429 | Authentication rate limit exceeded |

## Automated Testing

The project currently has 455 passing automated Python tests.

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
- Authentication rate limiting.
- Session inactivity and absolute expiration.
- Global session revocation.
- HTTP security headers.
- Request size and content type validation.
- Authentication event logging and privacy.
- Production configuration enforcement.
- Cloud application routing and deployment configuration.
- Streamed HTTP request body protection.
- Concurrent password operation limits.
- Journal metadata validation and persistence.
- SQLite and PostgreSQL journal schema migrations.
- Journal metadata account isolation.
- CSV metadata export and formula safety.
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
| Total tests | 455 |
| Passing tests | 455 |
| Failed tests | 0 |
| Test pass rate | 100% |
| Frontend production build | Passed |
| Backend application coverage | 96.64% |

### Test Coverage

Run the complete suite with coverage reporting:

```bash
python -m pytest --cov=main --cov=database --cov=analytics --cov=calculator --cov=exporter --cov=trade --cov=api --cov=auth --cov=auth_api --cov=sessions --cov=claim_legacy_trades --cov=rate_limiter --cov=request_limits --cov=auth_events --cov=production_config --cov=postgres_database --cov=postgres_schema --cov=postgres_trades --cov=postgres_users --cov=postgres_sessions --cov=postgres_rate_limiter --cov=cloud_app --cov-report=term-missing --cov-fail-under=95
```

Coverage measures all 22 backend application modules,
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

Continuous integration runs four independent validation jobs:

### Backend CI

- Python 3.13 environment.
- Clean dependency installation.
- Dependency consistency verification.
- Automated Python tests.
- PostgreSQL 17 service for isolated integration testing.
- Coverage measurement across all 22 application modules.
- Minimum coverage requirement of 95%.

### Frontend CI

- Node.js 26.15.1 environment.
- Reproducible npm installation from package-lock.json.
- npm dependency caching.
- ESLint validation.
- TypeScript compilation.
- Vite production build.

### Docker Integration CI

- Docker environment verification.
- Docker Compose configuration validation.
- Backend and frontend image builds.
- Containerized integration testing.
- Database persistence verification.
- Container security verification.

### Render Deployment Container CI

- Multi-stage production Docker image build.
- Combined React frontend and FastAPI runtime.
- Production database configuration enforcement.
- Non-root runtime verification.
- Request body size protection.
- Authentication and forwarded-header rate-limit testing.
- Trade management, analytics, and CSV export verification.
- Session revocation and security event logging.

All four jobs run on Ubuntu GitHub-hosted runners.

The workflow runs on pull requests to main, pushes to main,
and manual workflow dispatch.

## Security and Deployment Status

The application includes the following security controls:

- Argon2id password hashing.
- Maximum of two concurrent password operations per process.
- Hashed server-side session tokens.
- HTTP-only and SameSite Strict session cookies.
- Secure cookies outside explicitly enabled local development.
- Eight-hour absolute session expiration.
- Thirty-minute inactivity expiration.
- Individual and global session revocation.
- Account-specific trade ownership.
- CSRF protection and explicit CORS configuration.
- Database-backed authentication rate limiting.
- HTTP security response headers.
- Authentication request validation.
- Structured authentication event logging.
- Production configuration validation.
- Cloud gateway request-size protection.
- Production HSTS response headers.
- Proxy forwarding headers ignored by the deployment runtime.

### Authentication Rate Limits

Authentication requests are subject to rolling
fifteen-minute rate limits:

| Scope | Maximum requests |
|-------|------------------|
| Login per account identifier | 10 |
| Login per client IP | 40 |
| Registration per client IP | 5 |

Rate-limited requests return HTTP 429 with a Retry-After
header. These application-level controls do not replace
network-level abuse protection.

### Request Protection

Login and registration requests accept JSON bodies with
a maximum size of 16 KiB. Unexpected authentication fields
and passwords exceeding 128 characters are rejected.

The cloud gateway additionally enforces a general 1 MiB HTTP request body limit, including streamed request bodies.

Security event logging excludes passwords, session tokens,
email addresses, usernames, IP addresses, and request bodies.

### Production Configuration

The following environment variables configure production mode:

| Variable | Production value |
|----------|------------------|
| TRADING_JOURNAL_ENV | production |
| TRADING_JOURNAL_LOCAL_DEV | 0 |
| TRADING_JOURNAL_ORIGIN | Canonical HTTPS application origin |
| TRADING_JOURNAL_DATABASE_URL | Secret PostgreSQL connection URL |

Production mode rejects invalid origins and insecure local
development settings.

Swagger UI, ReDoc, and OpenAPI schema endpoints are disabled
in production mode.

### Remaining Deployment Requirements

The application has undergone local security hardening,
automated testing, and initial public deployment verification.
A comprehensive production security audit remains pending.

Remaining considerations include:

- Continued HTTPS and reverse proxy security verification.
- Trusted proxy and client IP configuration.
- Continued frontend CSP and HSTS verification.
- Live session cookie security verification.
- Email ownership verification.
- Password recovery.
- Compromised password screening.
- Centralized security monitoring and log retention.
- Automated database backups and recovery verification.
- Production deployment security review.

Do not expose the local development server to the
public internet.

Never commit database files, database backups, real
credentials, session tokens, or private configuration.

## Development Roadmap

### Implemented

- [x] Command-line trading journal.
- [x] SQLite persistence.
- [x] PostgreSQL database integration.
- [x] Secure cloud database connectivity.
- [x] Dual-database application support.
- [x] PostgreSQL integration and end-to-end testing.
- [x] REST API.
- [x] Web-based trading dashboard.
- [x] Trade management interface.
- [x] Advanced performance analytics.
- [x] Equity curve visualization.
- [x] Risk and position size calculator.
- [x] CSV trade history export.
- [x] User registration and authentication.
- [x] Session management.
- [x] Authentication rate limiting.
- [x] Session security hardening.
- [x] Security headers and request validation.
- [x] Authentication event logging.
- [x] Production configuration validation.
- [x] Account-specific trade ownership.
- [x] Historical trade migration.
- [x] Automated testing and continuous integration.
- [x] Backend and frontend Docker containerization.
- [x] Nginx reverse proxy.
- [x] Docker Compose orchestration.
- [x] Persistent Docker database storage.
- [x] Docker integration testing.
- [x] Combined cloud application gateway.
- [x] Render deployment Docker image.
- [x] Cloud gateway integration testing.
- [x] Password operation concurrency protection.
- [x] Automated Render container smoke tests.
- [x] Render container CI configuration.
- [x] Public demo hosting on Render.
- [x] Neon PostgreSQL cloud database deployment.
- [x] Live HTTPS and API verification.
- [x] Database persistence across service restarts.

- [x] Trade timeframe and session recording.
- [x] Trading plan adherence tracking.
- [x] Enhanced journal search and filtering.
- [x] Journal metadata CSV export.

### Planned

- [ ] Trading session analytics.
- [x] Trading strategy classification.
- [ ] Trading psychology journal.
- [x] Trade notes and tagging.
- [ ] Trade screenshot attachments.
- [ ] Trading calendar and date filters.
- [ ] Broker and exchange integration.
- [ ] Open and pending trade management.
- [ ] Multiple trading accounts.
- [ ] AI-powered trading performance insights.
- [ ] Account settings and password recovery.
- [ ] Additional production security review.
- [ ] Automated deployment.
- [ ] Production-grade hosting and operational readiness.
- [ ] Additional live security testing.

## Project Status

Active development with a publicly accessible portfolio demo.

The current application provides an authenticated
full-stack trading journal with persistent storage,
trade management, interactive performance visualization,
advanced analytics, risk calculations, and CSV exports.

The latest local verification includes 455 passing
automated Python tests, a successful frontend
production build, and a functional Docker Compose
environment with verified database persistence. The combined Render deployment image has also passed local smoke testing.

## Disclaimer

This application is designed for trade journaling,
risk calculation, and performance analysis.

It does not execute trades, guarantee trading profits,
or provide personalized financial advice.
