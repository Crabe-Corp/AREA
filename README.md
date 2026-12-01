# AREA

Automation software suite (IFTTT / Zapier-style) — **Epitech Tek3**, composed of an **Application Server** (REST API), a **Web Client**, and an **Android Mobile Client**.

---

## Selected Tech Stack (Milestone 1 — Plan)

- **Back-end**: **FastAPI** (Python 3, Pydantic v2, Uvicorn, Pytest)
- **Persistence & Queue**: **PostgreSQL 17** (`JSONB` + `GIN` index, OAuth2 tokens encrypted with `AES-256-GCM`) + **Redis 7.4**
- **Android Mobile**: **Flutter** (Dart, `Semantics` for WCAG 2.1 AA)
- **Containerization**: **Docker Compose** (pinned Alpine images, zero `:latest` tags)

---

## Explorations & POCs (Milestone 1)

| Domain | Directory | Description |
|---|---|---|
| **Back-end (FastAPI — selected)** | `poc/backend/FastAPI` | OpenAPI v3, `/about.json`, safe validation & interpolation, conditional engine (`15/15` `pytest` tests) |
| **Back-end (NestJS)** | `poc/backend/NestJS` | TypeScript / NestJS 11 comparison + Swagger (`12/12` Jest tests) |
| **Back-end (Go / Gin)** | `poc/backend/GO` | Go / Gin comparison + Swaggo + micro-benchmarks (`11/11` tests) |
| **Persistence & Crypto** | `poc/database/` | `PostgreSQL 17` vs `MySQL 8.4` vs `MongoDB 8` vs `SQLite` benchmarks + `AES-256-GCM` |
| **Comparative Benchmarks** | `poc/benchmark.md` | Measured results (Go vs NestJS vs FastAPI & DBs) |
| **Mini-App & Docker Maquette** | `maquette/` | Minimal assembled app (FastAPI + React/Vite + Flutter + Nginx reverse proxy + Docker Compose with 3 isolated networks & fail-fast `.env`) |
| **Mobile (Flutter — selected)** | `poc/mobile/poc_mobile_flutter` | Interactive home screen with `Semantics` (TalkBack / WCAG accessibility) |
| **Mobile (Kotlin)** | `poc/mobile/poc_mobile_kotlin` | Jetpack Compose home screen with `Modifier.semantics` |

### Quick Start (Maquette & POCs)

```bash
# 1. Mini-App Maquette (Nginx Reverse Proxy + React/Vite + FastAPI + PostgreSQL + Redis)
cd maquette
cp .env.example .env   # Replace [PUT_..._HERE] placeholders before starting
docker compose up -d --build

# 2. Selected Back-end POC (FastAPI)
cd poc/backend/FastAPI
pip install -r requirements.txt
pytest -v
uvicorn src.main:app --reload   # Swagger UI at http://localhost:8000/docs

# 3. Selected Mobile POC (Flutter)
cd poc/mobile/poc_mobile_flutter
flutter pub get && flutter run
```
