# CI/CD & GitHub Governance (GitHub Actions)

This page documents all automated workflows configured in [`.github/workflows/`](../.github/workflows/) along with Pull Request governance rules.

---

## 1. CI Workflows Overview

| Name | File | Trigger (`on:`) | Tools & Role |
|---|---|---|---|
| **PetrovaLine** | [`ci-secret-scan.yml`](../.github/workflows/ci-secret-scan.yml) | `push`, `pull_request` | **Gitleaks** (full history scan with `fetch-depth: 0` + `--redact`) & validation of `[PUT_..._HERE]` placeholders in `.env.example` (`SYS-SECRETS`) |
| **NorthStar** | [`ci-linter-scan.yml`](../.github/workflows/ci-linter-scan.yml) | `push`, `pull_request` | Parallel linters per stack: **Ruff** (`0.17.6`) for Python, **ESLint / `tsc`** for Web, **`dart format` + `flutter analyze`** for Mobile, **Hadolint** (`v2.12.0`) for Dockerfiles |
| **ProximaCentori** | [`ci-build.yml`](../.github/workflows/ci-build.yml) | `pull_request` | `docker compose config` validation, image builds (`api`, `svc_discord`, `svc_github`, `client_web`), live smoke test on `/about.json`, and `client.apk` build + artifact upload |
| **JamesWebb** | [`ci-test.yml`](../.github/workflows/ci-test.yml) | `pull_request` (`dev`, `main`, ...) | Automated test suites per stack: **`pytest -v`** (Back-end & Microservices), **`npm test`** (Web), **`flutter test`** (Mobile) |
| **ISS** | [`ci-vulnerability.yml`](../.github/workflows/ci-vulnerability.yml) | `schedule` (`0 3 * * *` UTC), `workflow_dispatch`, `pull_request` (dependency files / Dockerfiles) | CVE monitoring & blocking: **`pip-audit`** (Python), **`npm audit`** (Web), **Google `osv-scanner`** (Flutter), **Trivy** (`v0.36.0`, threshold `HIGH,CRITICAL`) on Docker images |
| **Deploy Docs** | [`docs-pages.yml`](../.github/workflows/docs-pages.yml) | `push` (`main`), `workflow_dispatch` | Builds and deploys the Astro Starlight documentation (`doc/site/`) to GitHub Pages |

---

## 2. Team Governance & PR Quality

- **[`.github/CODEOWNERS`](../.github/CODEOWNERS)**: automatically assigns responsible reviewers based on modified paths:
  - Infra, CI/CD, Docker, Reverse Proxy, `.env.example` → `@jobirck`
  - Back-end (`/backend/`) → `@LucasLhomme`, `@jobirck`
  - Front-end Web (`/frontend/`) → `@jawedlahrouri`
  - Mobile Android (`/mobile/`) → `@graigware`
  - Documentation (`/doc/`) → entire team
- **Pull Request Workflow**: PRs target `dev` (or `main` for releases) with backlog ID (`MVP-XX`), summary, test commands, and green CI required before merge.

---

## 3. CI Security Incident Log

- **2026-12-02 — 58 OS CVEs detected by Trivy on `mercury-api:1.0.0`**: resolved by migrating from `python:3.12.8-slim` to `python:3.12.16-slim@sha256:5b5fe805...` (immutable multi-arch digest) + pinning `libzstd1=1.5.7+dfsg-1+deb13u1`.
- **2026-12-07 — 6 `HIGH` OpenSSL QUIC alerts (`CVE-2026-107494`, `CVE-2026-124709`) on PR `dev → main`**: resolved by surgical pinning of `libssl3t64`, `openssl`, and `openssl-provider-legacy` to `3.5.10-1~deb13u1` in `backend/Dockerfile`.
  → Full report & evidence: [incident-trivy-cve-backend.md](./milestone-2/incident-trivy-cve-backend.md).
