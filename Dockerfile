FROM python:3.13-slim

# Python runtime configuration
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRADING_JOURNAL_DATABASE_PATH=/data/trading_journal.db

WORKDIR /app

# Install application dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check

# Copy application source files
COPY analytics.py api.py auth.py auth_api.py auth_events.py \
     calculator.py claim_legacy_trades.py database.py exporter.py \
     main.py production_config.py rate_limiter.py request_limits.py \
     sessions.py trade.py \
     postgres_database.py postgres_schema.py postgres_trades.py \
     postgres_users.py postgres_sessions.py postgres_rate_limiter.py ./

# Create a non-root application user
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --no-create-home app \
    && mkdir -p /data \
    && chown 10001:10001 /data

USER 10001:10001

# Backend port
EXPOSE 8000

# Application health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]

# Start the FastAPI application
CMD ["python", "-m", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]