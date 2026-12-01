# Guide Déploiement Reproductible (Docker & APK)

> **Exigence Sujet** : Un clone neuf configuré avec `.env.example` doit démarrer la stack complète via `docker compose` et produire un APK Android installable.
## 1. Commandes de Démarrage
```bash
cp .env.example .env
docker compose up --build
```
## 2. Endpoints & Artefacts Générés
- **Application Server (API)** : `http://localhost:8080`
- **Swagger / OpenAPI UI** : `http://localhost:8080/docs`
- **Service Discovery** : `http://localhost:8080/about.json`
- **Client Web** : `http://localhost:8081`
- **Client Mobile (APK Android)** : *[Chemin du volume/artefact ex: **`./builds/client.apk`**]*
