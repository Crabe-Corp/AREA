# Reproducible Deployment Guide (Docker & APK — `mercury` Stack)

> **Subject Requirement**: A fresh clone configured from `.env.example` must start the full stack via `docker compose` and produce an installable Android APK.

---

## 1. Infrastructure Architecture (`docker-compose.yml`)

The **`mercury`** stack extends the architecture defined in `archives/poc/infra/docker-infra-schema.drawio.png` (editable v2: [`archives/poc/infra/docker-infra-schema-v2.drawio`](../../archives/poc/infra/docker-infra-schema-v2.drawio)) with the local development SMTP server **Mailpit** (`mercury-mailpit`) for email verification (`MVP-07`), the async Redis worker (`mercury-worker`), and isolated connector microservices (`mercury-svc-discord`, `mercury-svc-github`):

```mermaid
flowchart LR
    Client["Web / Mobile / API Client"] -->|":8081"| Proxy["mercury-proxy (nginx:1.27.3-alpine)"]
    Dev["Dev Browser"] -->|":8025 (Web UI)"| Mailpit["mercury-mailpit (axllent/mailpit:v1.22.3)"]

    subgraph Solar["Solar_network (Front-end & Public Entry)"]
        Proxy -->|"/"| Web["mercury-web (React + Vite)"]
        Proxy -->|"/api, /about.json, /about, /docs, /redoc, /openapi.json, /health"| API["mercury-api (FastAPI Python 3.12.16-slim)"]
        Proxy -->|"/client.apk (ro)"| APK[("Volume apk_data")]
        Mobile["mercury-mobile (Flutter Builder)"] -->|"client.apk"| APK
    end

    subgraph TauCeti["TauCeti_network (Data & Internal Services)"]
        API -->|":5432 (asyncpg / Alembic)"| PG[("mercury-postgres (postgres:16.6-alpine)")]
        API -->|":6379"| Redis[("mercury-redis (redis:7.4.2-alpine)")]
        API -->|":1025 (SMTP)"| Mailpit
        Worker["mercury-worker (python -m src.worker)"] -->|":5432"| PG
        Worker -->|":6379 (BRPOP)"| Redis
        PG --- PGVol[("Volume postgres_data")]
        Redis --- RedisVol[("Volume redis_data")]
    end

    subgraph Epsilon["Epsilon_network (Worker & Connectors)"]
        API -->|":8000 (X-Internal-Token)"| Discord["mercury-svc-discord"]
        API -->|":8000 (X-Internal-Token)"| GitHub["mercury-svc-github"]
        Worker -->|":8000 (X-Internal-Token)"| Discord
        Worker -->|":8000 (X-Internal-Token)"| GitHub
    end
```

### Details of the 3 Isolated Docker Networks
- **`Solar_network`**: Nginx Reverse Proxy (`mercury-proxy`), Web Client (`mercury-web`), Mobile APK builder (`mercury-mobile`), API (`mercury-api`).
- **`TauCeti_network`**: **PostgreSQL** (`mercury-postgres`), **Redis** cache/queue (`mercury-redis`), and **Mailpit** dev SMTP server (`mercury-mailpit`) — PostgreSQL and Redis are **never exposed externally** and are accessible only from `mercury-api` and `mercury-worker`; Mailpit only exposes its read-only Web UI on `:8025` (SMTP port `:1025` stays internal).
- **`Epsilon_network`**: Internal network connecting `mercury-api` and `mercury-worker` to stateless connector microservices (`mercury-svc-discord`, `mercury-svc-github`) authenticated with `X-Internal-Token`.

### Reverse Proxy, Migrations & Security
- **Single Nginx Reverse Proxy (`mercury-proxy`)**:
  - Single entry point on port `8081` routing `/` to the Web client, `/api`, `/about.json`, `/about`, `/docs`, `/redoc`, `/openapi.json`, `/health` to FastAPI, and `/client.apk` to the shared `apk_data` volume.
- **Automatic Migrations**:
  - On `mercury-api` startup, `alembic upgrade head` runs automatically before `uvicorn` to keep the PostgreSQL schema up to date.
- **Security & Supply-chain**:
  - **Zero `:latest` / `:stable` tags**: every image is pinned to an explicit version (`nginx:1.27.3-alpine`, `postgres:16.6-alpine`, `redis:7.4.2-alpine`, `axllent/mailpit:v1.22.3`, `python:3.12.16-slim@sha256:5b5fe805...`).
  - **Fail-Fast secret policy**: no default password is hardcoded in `docker-compose.yml` (`${VAR:?...}` aborts startup immediately if `.env` is missing required values).
  - **Non-root API container** (`appuser`, UID `1000`).

---

## 2. Startup Commands

### Full Stack (Reverse Proxy + Web + API + Worker + Connectors + PostgreSQL + Redis + Mailpit)
```bash
cp .env.example .env
# Mandatory (fail-fast policy): replace all [PUT_..._HERE] placeholders in .env
docker compose up -d --build
```

### Back-end Stack Only (useful for API & worker development without the Web client)
```bash
docker compose up -d --build postgres redis mailpit svc_discord svc_github api worker
```

### Build the Android APK (`mobile` profile)
```bash
docker compose --profile mobile up --build
```
The `mercury-mobile` container compiles the Flutter app in release mode and writes `client.apk` into the shared `apk_data` volume (`/apk/client.apk`), automatically served by Nginx.

### Stop & Cleanup
```bash
docker compose down      # Stop containers (preserves database volumes)
docker compose down -v   # Stop containers + remove local volumes
```

---

## 3. Endpoints & Generated Artifacts

| Resource | URL | Target Service |
|---|---|---|
| **Web Client** | `http://localhost:8081` | `mercury-proxy` → `mercury-web` |
| **Application Server (API)** | `http://localhost:8081/api/v1/...` *(or `:8080/api/v1/...`)* | `mercury-proxy` → `mercury-api` |
| **API Healthcheck** | `http://localhost:8081/health` *(or `:8080/health`)* | `mercury-proxy` → `mercury-api` |
| **Swagger / OpenAPI v3 UI** | `http://localhost:8081/docs` *(or `:8080/docs`)* | `mercury-api` |
| **AREA Service Discovery** | `http://localhost:8081/about.json` *(or `:8080/about.json`)* | `mercury-api` |
| **Mobile Client (Android APK)** | `http://localhost:8081/client.apk` | `mercury-proxy` ← volume `apk_data:/apk/client.apk` |
| **Dev SMTP Mailbox (Mailpit)** | `http://localhost:8025` | `mercury-mailpit` (captures `MVP-07` verification emails) |
