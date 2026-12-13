# AREA — Backend (Application Server & Async Worker)

FastAPI REST API, workflow engine, autonomous hooks scheduler/poller, and Redis-backed async worker for the **AREA** automation platform.

## Architecture

- **API (`src/main.py`)**: FastAPI server exposing `/about.json`, `/health`, `/docs` (OpenAPI v3), `/api/v1/auth/*`, `/api/v1/services/*`, `/api/v1/workflows/*`, and `/api/v1/webhooks/github/{hook_id}`.
- **Workflow Engine (`src/engine/`)**: DAG/step validator, safe `{{ trigger.* }}` / `{{ step.* }}` interpolator, condition evaluator, preflight checks, pluggable `ServiceRegistry`, and `WorkflowRunner`.
- **Hooks (`src/hooks/`)**: Autonomous polling scheduler (`schedule` + microservice actions), Redis distributed lock & deduplicator, HMAC-SHA256 webhook verification, and AES-256-GCM secret encryption.
- **Async Worker (`src/worker.py`)**: Consumes workflow jobs from Redis (`WORKER_QUEUE_NAME`, default `area:workflow:jobs`) with retry/backoff, step timeouts, and graceful shutdown.
- **Database (`src/db/`, `alembic/`)**: PostgreSQL 16 with SQLAlchemy 2.x and Alembic migrations.

## Local Development

```bash
cd backend
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx ruff

# Run migrations (requires PostgreSQL)
alembic upgrade head

# Start API server
uvicorn src.main:app --reload --port 8080

# Start async worker (in another terminal, requires Redis + PostgreSQL)
python -m src.worker
```

## Tests & Linting

```bash
cd backend
python -m pytest -v
python -m ruff check .
python -m ruff format --check .
```

## Adding a Service Connector

See [HOWTOCONTRIBUTE.md](../HOWTOCONTRIBUTE.md) and the [Connector Guide](../doc/site/src/content/docs/guides/connectors.md).
