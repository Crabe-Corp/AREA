# CI GitHub Actions

## Secret checker (`ci-secret-scan.yml` — PetrovaLine)

Pour cette GitHub Action, on se base sur [gitleaks](https://github.com/gitleaks/gitleaks) pour détecter les fuites de secrets dans le code et l'historique Git, complété par une vérification des placeholders `[PUT_..._HERE]` dans les fichiers `.env.example`.

## Linter (`ci-linter-scan.yml` — NorthStar)

Un linter adapté par stack qui agit uniquement sur les répertoires concernés (`Ruff` pour Python/FastAPI, `ESLint`/`tsc` pour Web, `flutter analyze` pour Mobile, `Hadolint` pour Docker).

## Build & Tests (`ci-build.yml` — ProximaCentori / `ci-test.yml` — JamesWebb)

- Validation `docker compose config`, build des images, smoke test `/about.json` et compilation reproductible de l'APK Android.
- Exécution automatisée des suites de tests par stack (`pytest`, tests Web et Flutter).

## Audit de vulnérabilités (`ci-vulnerability.yml` — ISS)

Exécuté toutes les nuits via cron (`0 3 * * *`), manuellement (`workflow_dispatch`) et sur les PR touchant aux dépendances/Dockerfiles (`pip-audit`, `npm audit`, `osv-scanner`, `Trivy`).

- **Incident détecté & résolu (2026-12-02)** : 58 CVE OS détectées par Trivy sur `python:3.12.8-slim` → corrigé par passage à `python:3.12.16-slim` verrouillé par digest `@sha256` immuable. Voir le rapport complet : [incident-trivy-cve-backend.md](./milestone-2/incident-trivy-cve-backend.md).
