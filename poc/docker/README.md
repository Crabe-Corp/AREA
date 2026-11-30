# 🐳 POC Docker Compose Infrastructure Back-end

Ce dossier regroupe le POC d'orchestration de conteneurs pour la stack serveur et les services de données.

---

## Périmètre de ce POC
- **Validation du build multi-stage NestJS** avec utilisateur non-root (`USER node`, UID 1000).
- **Intégration PostgreSQL & Redis** avec images officielles ultra-légères basées sur Alpine Linux.
- **Zéro tag `:latest`** : versions verrouillées (`postgres:17.2-alpine`, `redis:7.4.2-alpine`, `node:22.13.0-alpine3.21`).
- **Healthchecks automatiques** assurant que le serveur attend que la base et le cache soient opérationnels avant de démarrer.

> *Note : Les POCs frontend web et mobile android sont réservés aux dossiers de vos coéquipiers.*

---

## Utilisation

```bash
cd poc/docker

# 1. Copier la configuration locale
cp .env.example .env

# 2. Démarrer la stack de conteneurs
docker compose up -d --build

# 3. Vérifier la santé des conteneurs
docker compose ps
```

Une fois démarré :
- **Serveur API (NestJS)** : `http://localhost:8080/about.json`
- **Swagger OpenAPI v3** : `http://localhost:8080/api-docs`
- **PostgreSQL** : `localhost:5432`
- **Redis** : `localhost:6379`

Pour arrêter :
```bash
docker compose down
```
