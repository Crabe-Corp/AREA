# AREA

Suite logicielle d'automatisation (style IFTTT / Zapier) — **Epitech Tek3**, composée d'un **Application Server** (API REST), d'un **Client Web** et d'un **Client Mobile Android**.

---

## Stack Technique Retenue (Milestone 1 — Plan)

- **Back-end** : **FastAPI** (Python 3, Pydantic v2, Uvicorn, Pytest)
- **Persistance & Queue** : **PostgreSQL 17** (`JSONB` + index `GIN`, tokens OAuth2 chiffrés en `AES-256-GCM`) + **Redis 7.4**
- **Mobile Android** : **Flutter** (Dart, `Semantics` pour WCAG 2.1 AA)
- **Conteneurisation** : **Docker Compose** (images Alpine versionnées, zéro `:latest`)

---

## Explorations & POCs (Milestone 1)

| Domaine | Dossier | Description |
|---|---|---|
| **Back-end (FastAPI — retenu)** | `poc/backend/FastAPI` | OpenAPI v3, `/about.json`, validation & interpolation sûre, moteur conditionnel (`15/15` tests `pytest`) |
| **Back-end (NestJS)** | `poc/backend/NestJS` | Comparatif TypeScript / NestJS 11 + Swagger + Dockerfile multi-stage (`12/12` tests Jest) |
| **Back-end (Go / Gin)** | `poc/backend/GO` | Comparatif Go / Gin + Swaggo + micro-benchmarks (`11/11` tests) |
| **Persistance & Crypto** | `poc/database/` | Benchmarks `PostgreSQL 17` vs `MySQL 8.4` vs `MongoDB 8` vs `SQLite` + `AES-256-GCM` |
| **Benchmarks comparatifs** | `poc/benchmark.md` | Résultats mesurés (Go vs NestJS vs FastAPI & BDD) |
| **Infrastructure Docker** | `poc/docker/` | Stack `docker-compose.yml`, `.env.example`, inventaire `DEPENDENCIES.md` |
| **Mobile (Flutter — retenu)** | `poc/poc_mobile_flutter` | Écran d'accueil interactif avec `Semantics` (accessibilité TalkBack / WCAG) |
| **Mobile (Kotlin)** | `poc/poc_mobile_kotlin` | Écran d'accueil Jetpack Compose avec `Modifier.semantics` |

### Lancement rapide des POCs

```bash
# 1. POC Back-end retenu (FastAPI)
cd poc/backend/FastAPI
pip install -r requirements.txt
pytest -v
uvicorn src.main:app --reload   # Swagger sur http://localhost:8000/docs

# 2. POC Docker Compose (serveur + PostgreSQL + Redis)
cd poc/docker
cp .env.example .env
docker compose up -d --build

# 3. POC Mobile retenu (Flutter)
cd poc/poc_mobile_flutter
flutter pub get && flutter run
```
