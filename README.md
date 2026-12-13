# AREA

Automation software suite (IFTTT / Zapier-style) — **Epitech Tek3**, composed of an **Application Server** (REST API + Async Redis Worker), a **Web Client**, and an **Android Mobile Client**.

---

## Documentation & Quick Links

- **Online Documentation (GitHub Pages)**: [https://crabe-corp.github.io/AREA/](https://crabe-corp.github.io/AREA/)
- **Documentation Source (`doc/site/`)**: Astro Starlight site with architecture diagrams, API reference, and connector guides (`cd doc/site && npm install && npm run dev`)
- **Adding a Service Connector**: [HOWTOCONTRIBUTE.md](HOWTOCONTRIBUTE.md)
- **Project Hub & Milestones**: [doc/README.md](doc/README.md)
- **API & Service Discovery (when running)**:
  - Web App (via Nginx): `http://localhost:8081`
  - Swagger / OpenAPI v3: `http://localhost:8080/docs`
  - Service Discovery: `http://localhost:8080/about.json`
  - Android APK download: `http://localhost:8081/client.apk`

## Quick Start (MVP — Docker Compose)

```bash
cp .env.example .env   # Replace all [PUT_..._HERE] placeholders before starting
docker compose up -d --build

# Optional: also build the Flutter Android APK
docker compose --profile mobile up -d --build
```

---

## Selected Tech Stack (Milestone 1 — Plan)

- **Back-end**: **FastAPI** (Python 3, Pydantic v2, Uvicorn, Pytest)
- **Persistence & Queue**: **PostgreSQL 16** (`postgres:16.6-alpine`, `JSONB` + `GIN` index, OAuth2 tokens & webhook secrets encrypted with `AES-256-GCM`) + **Redis 7.4**
- **Android Mobile**: **Flutter** (Dart, `Semantics` for WCAG 2.1 AA)
- **Containerization**: **Docker Compose** (pinned Alpine images, zero `:latest` tags)

---

## Explorations & POCs (Milestone 1)

| Domain | Directory | Description |
|---|---|---|
| **Back-end (FastAPI — selected)** | `archives/poc/backend/FastAPI` | OpenAPI v3, `/about.json`, safe validation & interpolation, conditional engine (`15/15` `pytest` tests) |
| **Back-end (NestJS)** | `archives/poc/backend/NestJS` | TypeScript / NestJS 11 comparison + Swagger (`12/12` Jest tests) |
| **Back-end (Go / Gin)** | `archives/poc/backend/GO` | Go / Gin comparison + Swaggo + micro-benchmarks (`11/11` tests) |
| **Persistence & Crypto** | `archives/poc/database/` | `PostgreSQL 17` vs `MySQL 8.4` vs `MongoDB 8` vs `SQLite` benchmarks + `AES-256-GCM` |
| **Comparative Benchmarks** | `archives/poc/benchmark.md` | Measured results (Go vs NestJS vs FastAPI & DBs) |
| **Mini-App & Docker Maquette** | `archives/maquette/` | Minimal assembled app (FastAPI + React/Vite + Flutter + Nginx reverse proxy + Docker Compose with 3 isolated networks & fail-fast `.env`) |
| **Mobile (Flutter — selected)** | `archives/poc/mobile/poc_mobile_flutter` | Interactive home screen with `Semantics` (TalkBack / WCAG accessibility) |
| **Mobile (Kotlin)** | `archives/poc/mobile/poc_mobile_kotlin` | Jetpack Compose home screen with `Modifier.semantics` |

### Quick Start (Maquette & POCs)

```bash
# 1. Mini-App Maquette (Nginx Reverse Proxy + React/Vite + FastAPI + PostgreSQL + Redis)
cd archives/maquette
cp .env.example .env   # Replace [PUT_..._HERE] placeholders before starting
docker compose up -d --build

# 2. Selected Back-end POC (FastAPI)
cd archives/poc/backend/FastAPI
pip install -r requirements.txt
pytest -v
uvicorn src.main:app --reload   # Swagger UI at http://localhost:8000/docs

# 3. Selected Mobile POC (Flutter)
cd archives/poc/mobile/poc_mobile_flutter
flutter pub get && flutter run
```
