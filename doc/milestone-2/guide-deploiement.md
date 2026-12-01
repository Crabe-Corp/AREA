# Reproducible Deployment Guide (Docker & APK)

> **Project Requirement**: A fresh clone configured with `.env.example` must start the full stack via `docker compose` and produce an installable Android APK.
## 1. Startup Commands
```bash
cp .env.example .env
docker compose up --build
```
## 2. Generated Endpoints & Artifacts
- **Application Server (API)**: `http://localhost:8080`
- **Swagger / OpenAPI UI**: `http://localhost:8080/docs`
- **Service Discovery**: `http://localhost:8080/about.json`
- **Web Client**: `http://localhost:8081`
- **Mobile Client (Android APK)**: *[Volume/artifact path e.g.: **`./builds/client.apk`**]*
