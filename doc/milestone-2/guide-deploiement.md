# Guide de Déploiement Reproductible (Docker & APK — Stack `mercury`)

> **Exigence Sujet** : Un clone neuf configuré à partir de `.env.example` doit démarrer la stack complète via `docker compose` et produire un APK Android installable.

---

## 1. Architecture de l'Infrastructure (`docker-compose.yml`)

La stack **`mercury`** étend l'architecture définie dans `poc/infra/docker-infra-schema.drawio.png` (nouvelle version éditable : [`poc/infra/docker-infra-schema-v2.drawio`](../../poc/infra/docker-infra-schema-v2.drawio)) avec l'ajout du serveur SMTP de développement **Mailpit** (`mercury-mailpit`) pour la vérification d'email (`MVP-07`) :

```mermaid
flowchart LR
    Client["Client Web / Mobile / API"] -->|":8081"| Proxy["mercury-proxy (nginx:1.27.3-alpine)"]
    Dev["Navigateur Dev"] -->|":8025 (Web UI)"| Mailpit["mercury-mailpit (axllent/mailpit:v1.22.3)"]

    subgraph Solar["Solar_network (Front & Exposition)"]
        Proxy -->|"/"| Web["mercury-web (React + Vite)"]
        Proxy -->|"/api, /about.json, /docs"| API["mercury-api (FastAPI Python 3.12.16-slim)"]
        Proxy -->|"/client.apk (ro)"| APK[("Volume apk_data")]
        Mobile["mercury-mobile (Flutter Builder)"] -->|"client.apk"| APK
    end

    subgraph TauCeti["TauCeti_network (Données & Services internes)"]
        API -->|":5432 (asyncpg / Alembic)"| PG[("mercury-postgres (postgres:16.6-alpine)")]
        API -->|":6379"| Redis[("mercury-redis (redis:7.4.2-alpine)")]
        API -->|":1025 (SMTP)"| Mailpit
        PG --- PGVol[("Volume postgres_data")]
        Redis --- RedisVol[("Volume redis_data")]
    end

    subgraph Epsilon["Epsilon_network (Connecteurs)"]
        API -.->|"Futurs workers / connecteurs"| Future["Workers AREA"]
    end
```

### Détail des 3 réseaux Docker isolés
- **`Solar_network`** : Reverse Proxy Nginx (`mercury-proxy`), Client Web (`mercury-web`), Client Mobile builder (`mercury-mobile`), API (`mercury-api`).
- **`TauCeti_network`** : Base de données **PostgreSQL** (`mercury-postgres`), cache/queue **Redis** (`mercury-redis`) et serveur SMTP de dev **Mailpit** (`mercury-mailpit`) — PostgreSQL et Redis ne sont **jamais exposés à l'extérieur**, accessibles uniquement depuis `mercury-api` ; Mailpit n'expose que son interface Web UI de lecture sur `:8025` (le port SMTP `:1025` reste interne).
- **`Epsilon_network`** : Réseau réservé à l'API et aux futurs microservices connecteurs.

### Reverse Proxy, Migrations & Sécurité
- **Reverse Proxy Nginx unique (`mercury-proxy`)** :
  - Point d'entrée unique sur le port `8081` routant `/` vers le Web, `/api`, `/about.json`, `/docs`, `/redoc`, `/openapi.json` vers FastAPI, et `/client.apk` vers le volume partagé `apk_data`.
- **Migrations automatiques** :
  - Au démarrage de `mercury-api`, `alembic upgrade head` s'exécute automatiquement avant `uvicorn` pour garantir un schéma PostgreSQL à jour.
- **Sécurité & Supply-chain** :
  - **Zéro tag `:latest` / `:stable`** : toutes les images sont verrouillées sur des versions précises (`nginx:1.27.3-alpine`, `postgres:16.6-alpine`, `redis:7.4.2-alpine`, `axllent/mailpit:v1.22.3`, `python:3.12.16-slim@sha256:5b5fe805...`).
  - **Politique *Fail-Fast* sur les secrets** : aucun mot de passe par défaut n'est hardcodé dans `docker-compose.yml` (`${VAR:?...}` bloque immédiatement le démarrage si `.env` n'est pas configuré).
  - **Conteneur API non-root** (`appuser`, UID `1000`).

---

## 2. Commandes de Démarrage

### Stack principale (Reverse Proxy + Web + API + PostgreSQL + Redis + Mailpit)
```bash
cp .env.example .env
# Obligatoire (politique fail-fast) : remplacer tous les placeholders [PUT_..._HERE] dans .env
docker compose up -d --build
```

### Stack back-end seule (utile pour développer l'API sans le client Web)
```bash
docker compose up -d --build postgres redis mailpit api
```

### Build de l'APK Android (profil `mobile`)
```bash
docker compose --profile mobile up --build
```
Le conteneur `mercury-mobile` compile l'application Flutter en mode release et dépose `client.apk` dans le volume partagé `apk_data` (`/apk/client.apk`), servi automatiquement par Nginx.

### Arrêt et nettoyage
```bash
docker compose down      # Arrêt des conteneurs (conserve les volumes BDD)
docker compose down -v   # Arrêt + suppression des volumes locaux
```

---

## 3. Endpoints & Artefacts Générés

| Ressource | URL | Service cible |
|---|---|---|
| **Client Web** | `http://localhost:8081` | `mercury-proxy` → `mercury-web` |
| **Application Server (API)** | `http://localhost:8081/api/...` *(ou `:8080`)* | `mercury-proxy` → `mercury-api` |
| **Swagger / OpenAPI v3 UI** | `http://localhost:8081/docs` *(ou `:8080/docs`)* | `mercury-api` |
| **Service Discovery AREA** | `http://localhost:8081/about.json` *(ou `:8080/about.json`)* | `mercury-api` |
| **Client Mobile (APK Android)** | `http://localhost:8081/client.apk` | `mercury-proxy` ← volume `apk_data:/apk/client.apk` |
| **Boîte mail SMTP de dev (Mailpit)** | `http://localhost:8025` | `mercury-mailpit` (capture les emails de vérification `MVP-07`) |
