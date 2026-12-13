# AREA — Maquette (Mini-Application d'Exploration — Milestone 1)

Cette **maquette** rassemble en un seul mini-projet fonctionnel les briques minimales validées lors de notre phase d'exploration technique (**Milestone 1 — Plan**). Son but est volontairement limité au strict minimum pour démontrer la prise en main de chaque stack choisie et leur intégration sous Docker.

---

## Ce que fait la mini-application

La maquette réunit nos **4 briques retenues** :

1. **Back-end — FastAPI (Python)** ([maquette/backend](./backend))
   - Expose la découverte dynamique **`GET /about.json`** alimentée par un `ServiceRegistry` (Google, GitHub, Discord, Microsoft, Notion).
   - Expose la documentation interactive **OpenAPI v3** (`/docs`, `/redoc`, `/openapi.json`).
   - Expose l'API **`/api/workflows`** avec validation structurelle à la sauvegarde, interpolation sécurisée (zéro `eval()`) et moteur d'exécution linéaire + conditionnel `IF / ELSE` (démo préchargée à 4 REActions).
   - Couvert par **15 tests automatisés Pytest**.
2. **Client Web — React + Vite (TypeScript)** ([maquette/web](./web))
   - Interface **AREA** avec navigation par onglets (**Accueil**, **Routines**, **Explorer**, **Services**).
   - Permet d'activer/désactiver des routines, de simuler leur exécution et d'en créer de nouvelles localement.
3. **Client Mobile — Flutter (Dart)** ([maquette/mobile](./mobile))
   - Application mobile Material 3 reprenant la page d'accueil **AREA** (affichage et activation/désactivation de routines, barre de navigation inférieure).
   - Distincte du framework Web (Flutter vs React) conformément à la consigne.
4. **Infrastructure — Docker Compose** ([maquette/docker-compose.yml](./docker-compose.yml))
   - Inspirée directement du schéma [poc/infra/docker-infra-schema.drawio.png](../poc/infra/docker-infra-schema.drawio.png) :
     - **3 réseaux isolés** : `frontend_network`, `data_network` (Postgres + Redis isolés), `service_network` (prêt pour les futurs microservices de services).
     - **Reverse Proxy Nginx** unique routant le Web, l'API et le fichier `/client.apk` depuis le volume partagé `apk_data`.
     - **Versions strictement verrouillées** (aucun tag `:latest` ou `:stable`).

---

## Architecture de la Maquette

```text
maquette/
├── docker-compose.yml        # Orchestration (3 réseaux + Reverse Proxy + volume /apk)
├── .env.example              # Variables d'environnement
├── reverse-proxy/
│   └── nginx.conf            # Routage Web (/), API (/api, /about.json, /docs), APK (/client.apk)
├── backend/                  # API FastAPI + tests Pytest + Dockerfile (python:3.12.8-slim)
├── web/                      # App React + Vite + Dockerfile multi-stage (node:22.13.0 -> nginx:1.27.3)
└── mobile/                   # App Flutter + Dockerfile builder APK (flutter:3.29.3)
```

---

## Lancer la Maquette

### 1. Lancer Web + API + Postgres + Redis via Docker Compose
```bash
cd maquette
cp .env.example .env
# Éditer .env pour remplacer les placeholders [PUT_..._HERE] par vos propres valeurs
docker compose up --build
```
*(Politique **fail-fast** : aucun secret par défaut n'est hardcodé dans `docker-compose.yml` ; Docker Compose bloque le démarrage si une variable obligatoire est absente ou vide.)*

### 2. Accéder aux services
- **Application Web (via Reverse Proxy)** : `http://localhost:8081`
- **Service Discovery `/about.json`** : `http://localhost:8081/about.json` *(ou `http://localhost:8080/about.json`)*
- **Documentation OpenAPI / Swagger** : `http://localhost:8081/docs` *(ou `http://localhost:8080/docs`)*
- **API Workflows** : `http://localhost:8081/api/workflows`

### 3. (Optionnel) Builder l'APK Flutter dans le volume partagé `/apk`
```bash
docker compose --profile mobile up --build
```
Une fois le build terminé, l'APK est exposé directement sur : `http://localhost:8081/client.apk`.

### 4. Lancer les tests unitaires du Back-end (sans Docker)
```bash
cd maquette/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```
