# CI/CD & Gouvernance GitHub (GitHub Actions)

Cette page documente l'ensemble des workflows automatisés configurés dans [`.github/workflows/`](../.github/workflows/) ainsi que les règles de gouvernance des Pull Requests.

---

## 1. Vue d'ensemble des Workflows CI

| Nom | Fichier | Déclencheur (`on:`) | Outils & Rôle |
|---|---|---|---|
| **PetrovaLine** | [`ci-secret-scan.yml`](../.github/workflows/ci-secret-scan.yml) | `push`, `pull_request` | **Gitleaks** (scan complet avec `fetch-depth: 0` + `--redact`) & contrôle des placeholders `[PUT_..._HERE]` dans `.env.example` (`SYS-SECRETS`) |
| **NorthStar** | [`ci-linter-scan.yml`](../.github/workflows/ci-linter-scan.yml) | `push`, `pull_request` | Linters parallèles par stack : **Ruff** (`0.17.6`) pour Python, **ESLint / `tsc`** pour Web, **`dart format` + `flutter analyze`** pour Mobile, **Hadolint** (`v2.12.0`) pour Dockerfiles |
| **ProximaCentori** | [`ci-build.yml`](../.github/workflows/ci-build.yml) | `pull_request` | Validation `docker compose config`, build images (`api`, `client_web`), smoke test live sur `/about.json`, et compilation + upload artefact de `client.apk` |
| **JamesWebb** | [`ci-test.yml`](../.github/workflows/ci-test.yml) | `pull_request` (`dev`, `main`, …) | Exécution des tests automatisés par stack : **`pytest -v`** (Back-end), **`npm test`** (Web), **`flutter test`** (Mobile) |
| **ISS** | [`ci-vulnerability.yml`](../.github/workflows/ci-vulnerability.yml) | `schedule` (`0 3 * * *` UTC), `workflow_dispatch`, `pull_request` (fichiers de deps/Dockerfiles) | Veille & blocage CVE : **`pip-audit`** (Python), **`npm audit`** (Web), **Google `osv-scanner`** (Flutter), **Trivy** (`v0.36.0`, seuil `HIGH,CRITICAL`) sur l'image Docker |

---

## 2. Gouvernance d'équipe & Qualité des PR

- **[`.github/CODEOWNERS`](../.github/CODEOWNERS)** : assigne automatiquement les relecteurs responsables selon les fichiers modifiés :
  - Infra, CI/CD, Docker, Reverse Proxy, `.env.example` → `@jobirck`
  - Back-end (`/backend/`) → `@LucasLhomme`, `@jobirck`
  - Front-end Web (`/web/`) → `@jawedlahrouri`
  - Mobile Android (`/mobile/`) → `@graigware`
  - Documentation (`/doc/`) → toute l'équipe
- **[`.github/pull_request_template.md`](../.github/pull_request_template.md)** : modèle automatique de Pull Request imposant l'ID Backlog (`MVP-XX`), le résumé, les commandes de test et une checklist sécurité/qualité avant review.

---

## 3. Journal d'incidents sécurité CI

- **2026-12-02 — 58 CVE OS détectées par Trivy sur `mercury-api:1.0.0`** : résolu par migration de `python:3.12.8-slim` vers `python:3.12.16-slim@sha256:5b5fe805...` (digest multi-arch immuable) + épinglage `libzstd1=1.5.7+dfsg-1+deb13u1`.
- **2026-12-07 — 6 alertes `HIGH` OpenSSL QUIC (`CVE-2026-107494`, `CVE-2026-124709`) sur PR `dev → main`** : résolu par épinglage chirurgical de `libssl3t64`, `openssl` et `openssl-provider-legacy` en `3.5.10-1~deb13u1` dans `backend/Dockerfile`.
  → Rapport complet & preuves : [incident-trivy-cve-backend.md](./milestone-2/incident-trivy-cve-backend.md).
