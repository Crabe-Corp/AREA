# Guide de Déploiement Reproductible (Docker & APK — Stack `mercury`)

> **Exigence Sujet** : Un clone neuf configuré à partir de `.env.example` doit démarrer la stack complète via `docker compose` et produire un APK Android installable.

---

## 1. Architecture de l'Infrastructure (`docker-compose.yml`)

La stack **`mercury`** reprend l'architecture définie dans `poc/infra/docker-infra-schema.drawio.png` :

- **3 réseaux Docker isolés** :
  - `Solar_network` : Reverse Proxy Nginx (`mercury-proxy`), Client Web (`mercury-web`), Client Mobile builder (`mercury-mobile`), API (`mercury-api`).
  - `TauCeti_network` : Base de données **PostgreSQL** (`mercury-postgres`) et cache/queue **Redis** (`mercury-redis`) — **jamais exposés à l'extérieur**, accessibles uniquement depuis `mercury-api`.
  - `Epsilon_network` : Réseau réservé à l'API et aux futurs microservices connecteurs.
- **Reverse Proxy Nginx unique (`mercury-proxy`)** :
  - Point d'entrée unique sur le port `8081` routant `/` vers le Web, `/api`, `/about.json`, `/docs`, `/redoc`, `/openapi.json` vers FastAPI, et `/client.apk` vers le volume partagé `apk_data`.
- **Sécurité & Supply-chain** :
  - **Zéro tag `:latest` / `:stable`** : toutes les images sont verrouillées sur des versions précises (`nginx:1.27.3-alpine`, `postgres:16.6-alpine`, `redis:7.4.2-alpine`, `python:3.12.16-slim@sha256:5b5fe805...`).
  - **Politique *Fail-Fast* sur les secrets** : aucun mot de passe par défaut n'est hardcodé dans `docker-compose.yml` (`${VAR:?...}` bloque immédiatement le démarrage si `.env` n'est pas configuré).
  - **Conteneur API non-root** (`appuser`, UID `1000`).

---

## 2. Commandes de Démarrage

### Stack principale (Reverse Proxy + Web + API + PostgreSQL + Redis)
```bash
cp .env.example .env
# Obligatoire (politique fail-fast) : remplacer tous les placeholders [PUT_..._HERE] dans .env
docker compose up -d --build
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
