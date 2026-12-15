# Tests End-to-End (E2E) — Playwright (Milestone 2)

Cette documentation explique comment lancer, comprendre et étendre la suite de tests **End-to-End (E2E)** Playwright du projet **AREA**.

---

## 1. Objectif & périmètre

Les tests E2E pilotent un **vrai navigateur Chromium** contre la stack Docker complète (`Nginx → React → FastAPI → PostgreSQL → Redis/Worker → Mailpit → svc_github / svc_discord`).

- **100 % réel côté AREA** : inscription, email SMTP capturé par Mailpit, vérification d'email, JWT + sessions Postgres, chiffrement AES-256-GCM des configs OAuth2 & clés API, validation Preflight, persistance des workflows et rendu UI.
- **Appels sortants externes** : la suite workflow utilise `/dry-run` (payload exemple du trigger) afin d'être exécutable sans secrets GitHub/Discord réels et sans spammer des comptes externes.

---

## 2. Prérequis & lancement

### 1. Démarrer la stack complète
```bash
docker compose up -d --build
```
*(Vérifier que `TOKEN_ENCRYPTION_KEY`, `JWT_SECRET`, `INTERNAL_SERVICE_SECRET` et les variables Postgres sont bien renseignés dans `.env`.)*

### 2. Installer Chromium Playwright *(1 seule fois)*
```bash
cd frontend/src/web
npx playwright install chromium
```

### 3. Exécuter les tests
```bash
# Mode headless (CI / terminal)
npm run test:e2e

# Mode interactif avec timeline, snapshots DOM et requêtes réseau
npm run test:e2e:ui

# Ouvrir le rapport HTML après exécution
npx playwright show-report
```

### Variables d'environnement optionnelles
| Variable | Défaut | Rôle |
|---|---|---|
| `E2E_BASE_URL` | `http://localhost:8081` | URL du reverse proxy AREA |
| `E2E_MAILPIT_URL` | `http://localhost:8025` | URL de l'API Mailpit utilisée pour lire les emails de vérification |

---

## 3. Scénarios couverts (6 tests dans 4 fichiers)

Configuration : [playwright.config.ts](../../frontend/src/web/playwright.config.ts) (`workers: 1`, Chromium Desktop, screenshots et traces conservés sur échec).

| Fichier | Scénario testé | Vérifications clés |
|---|---|---|
| [01-system.spec.ts](../../frontend/src/web/e2e/01-system.spec.ts) | **Endpoints système** (`3 tests`) | `GET /about.json` expose `github`, `discord`, `schedule` ; `GET /health` répond `200` en `< 1s` ; `/docs` et `/openapi.json` (OpenAPI 3.x) exposent les routes MVP. |
| [02-auth.spec.ts](../../frontend/src/web/e2e/02-auth.spec.ts) | **Auth locale (`MVP-07`)** (`1 test`) | `/register` dans l'UI → récupération du lien `/verify-email?token=...` via l'API Mailpit → activation du compte → `/login` → `GET /api/v1/auth/me` (`is_verified: true`) → rejet mauvais mot de passe (`401`) → `/logout` + révocation du `refresh_token`. |
| [03-services.spec.ts](../../frontend/src/web/e2e/03-services.spec.ts) | **Services externes (`MVP-09`)** (`1 test`) | Ajout d'un service OAuth2 custom via le formulaire UI (`OAuthConfigForm`) → vérif `source: "db"`, `configured: true`, secret chiffré jamais exposé en clair, `/authorize` génère l'URL + `state` signé → connexion Discord via `ApiKeyConfigForm` (`POST /credentials`) → vérif `connected: true` → déconnexion (`DELETE`). |
| [04-workflow.spec.ts](../../frontend/src/web/e2e/04-workflow.spec.ts) | **Workflow E2E (`AREA`)** (`1 test`) | Vérifie que `enabled: true` sans credentials connectés est bloqué en `422` par `Preflight` → crée une AREA complète (`1 Trigger + 1 Condition eq + 2 REActions`) en brouillon (`201`) → exécute `/dry-run` (`status: "success"`, `steps_count >= 2`) → vérifie l'affichage dans `/routines` → supprime l'AREA de test. |

---

## 4. Fonctionnement des helpers ([e2e/helpers.ts](../../frontend/src/web/e2e/helpers.ts))

- **`waitForVerificationUrl(request, email)`** : interroge `GET http://localhost:8025/api/v1/messages` puis `/api/v1/message/{id}` jusqu'à réception de l'email envoyé par FastAPI, et extrait l'URL `/verify-email?token=...`.
- **`registerVerifyAndLogin(page, request)`** : crée un compte unique (`@example.com`), le vérifie via Mailpit et ouvre une session authentifiée dans Chromium.
- **`ensureAuthenticatedSession(page, request)`** : réutilise une session vérifiée (mise en cache dans `test-results/.e2e-session.json` et validée via `/api/v1/auth/me`) entre `03-services` et `04-workflow`, afin d'éviter de déclencher le rate-limiter anti-brute-force de l'API tout en gardant `02-auth` 100 % isolé.

---

## 5. Artefacts & débogage

En cas d'échec, Playwright génère automatiquement dans `frontend/src/web/test-results/` (dossier ignoré par Git et ESLint) :
- `error-context.md` : snapshot accessible de la page + ligne exacte en échec ;
- captures d'écran (`screenshot: 'only-on-failure'`) et traces (`trace: 'on-first-retry'`).
