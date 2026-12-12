---
title: Configuration (.env)
description: All environment variables for Docker Compose, FastAPI, Hooks, and the Async Redis Worker.
---

AREA follows a **fail-fast** secret policy: no default passwords or signing keys are hardcoded in `docker-compose.yml`.

## Core & Secrets

| Variable | Required | Default | Description |
|---|---|---|---|
| `POSTGRES_USER` | Yes | — | PostgreSQL username |
| `POSTGRES_PASSWORD` | Yes | — | PostgreSQL password |
| `POSTGRES_DB` | Yes | — | PostgreSQL database name |
| `JWT_SECRET` | Yes | — | Signing key for user JWT tokens |
| `INTERNAL_SERVICE_SECRET` | Yes | — | Shared `X-Internal-Token` between API/Worker and connectors |
| `PROXY_PORT` | No | `8081` | External Nginx port |
| `API_PORT` | No | `8080` | External FastAPI port |

## Hooks & Scheduler

| Variable | Default | Description |
|---|---|---|
| `HOOK_SECRET_ENCRYPTION_KEY` | Derived from `INTERNAL_SERVICE_SECRET` | AES-256-GCM key for webhook secrets |
| `HOOKS_SCHEDULER_ENABLED` | `true` | Enable autonomous polling scheduler in API |
| `HOOKS_TICK_INTERVAL_SEC` | `5.0` | Scheduler tick interval in seconds |

## Async Worker & Redis Broker (`ENG-ASYNC`)

| Variable | Default | Description |
|---|---|---|
| `WORKER_QUEUE_NAME` | `area:workflow:jobs` | Redis list key used as job queue |
| `WORKER_ASYNC_EXECUTION_ENABLED` | `true` | Dispatch hook events via Redis instead of inline execution |
| `WORKER_ASYNC_API_DEFAULT` | `false` (`true` in Docker) | Default `POST /execute` to async queue mode |
| `WORKER_BRPOP_TIMEOUT_SEC` | `2` | Redis `BRPOP` polling timeout |
| `WORKER_MAX_CONCURRENT_JOBS` | `10` | Max concurrent jobs executed by a worker instance |
| `WORKER_STEP_TIMEOUT_SEC` | `10.0` | Per-reaction HTTP/execution timeout in seconds |
| `WORKER_RUN_TIMEOUT_SEC` | `60.0` | Global workflow run timeout in seconds |
| `WORKER_MAX_RETRIES` | `2` | Max retries for transient connector errors |
| `WORKER_RETRY_BASE_DELAY_SEC` | `0.25` | Base exponential backoff delay |
| `WORKER_RETRY_MAX_WAIT_SEC` | `2.0` | Upper bound for inline retry backoff |
| `WORKER_SHUTDOWN_GRACE_SEC` | `10.0` | Graceful drain timeout on `SIGINT` / `SIGTERM` |
