# ✅ Backlog & Tasks (Plan / MVP / Final)

| ID | Task | Milestone | Track | Priority | Status | Assignee | Dependencies |
|---|---|---|---|---|---|---|---|
| SEC-THREAT | [Catalog 3pts] SEC-THREAT — STRIDE threat model + attack replay + 2 detections | Final (M3) | Security | P1 - High | To do | Gregwareeee | SEC-SSRF, SEC-AUTH |
| AI-GUARD | [Catalog 2pts] AI-GUARD — Corpus ≥20 payloads + reversible PII masking | Final (M3) | Security | P1 - High | To do | Lucas | MVP-10 |
| SEC-GDPR | [Catalog 2pts] SEC-GDPR — Data inventory + Web JSON export + DELETE /me | Final (M3) | Security | P1 - High | To do | Gregwareeee | MVP-06, MVP-17 |
| SEC-SSRF | [Catalog 2pts] SEC-SSRF — Private/loopback IP blocking + DNS rebinding + logs | Final (M3) | Security | P1 - High | To do | Gregwareeee | MVP-14 |
| AI-EVAL | [Catalog 2pts] AI-EVAL — Labeled dataset ≥15 samples + reproducible metric + 2 measurements | Final (M3) | Doc / Quality | P1 - High | To do | Gregwareeee | AI-NODE |
| ENG-ADMIN | [Catalog 2pts] ENG-ADMIN — Admin panel (inspect/disable users & services + audit) | Final (M3) | Back-end | P1 - High | To do | Jawed | MVP-07, MVP-17 |
| AI-NODE | [Catalog 3pts] AI-NODE — Abstract LLM node + deterministic mode + cache + dry-run | Final (M3) | Back-end | P1 - High | To do | Lucas | MVP-10 |
| ENG-TEMPLATES | [Catalog 3pts] ENG-TEMPLATES — Portable template export/import without tokens | Final (M3) | Web | P1 - High | To do | Jawed | MVP-18 |
| SYS-K8S | [Catalog 3pts] SYS-K8S — K8s manifests + multi-replicas + demo cluster | Final (M3) | Infra / CI | P1 - High | To do | Joseph | MVP-02 |
| SEC-CRYPTO | [Catalog 2pts] SEC-CRYPTO — AES-256-GCM token encryption + tamper proof | MVP (M2) | Security | P0 - Critical | To do | Joseph | MVP-06 |
| SYS-RELEASE | [Catalog 2pts] SYS-RELEASE — SHA-tagged images + APK release + auto rollback | Final (M3) | Infra / CI | P1 - High | To do | Joseph | MVP-02, MVP-20 |
| SYS-OBS | [Catalog 3pts] SYS-OBS — Immutable logs + Prometheus metrics + Grafana + Web view | Final (M3) | Infra / CI | P1 - High | To do | Lucas | MVP-04, MVP-06 |
| SYS-BACKUP | [Catalog 2pts] SYS-BACKUP — Timestamped pg_dump backups + 1-command restore | Final (M3) | Infra / CI | P1 - High | To do | Joseph | MVP-06 |
| ENG-EXT | [Catalog 2pts] ENG-EXT — Extensible node interface + HOWTOCONTRIBUTE + /about.json | MVP (M2) | Back-end | P1 - High | To do | Lucas | MVP-01, MVP-04 |
| SYS-HEALTH | [Catalog 1pt] SYS-HEALTH — /health endpoint (< 1s) DB/Auth/Worker | MVP (M2) | Infra / CI | P0 - Critical | To do | Joseph | MVP-02, MVP-06 |
| ENG-ASYNC | [Catalog 3pts] ENG-ASYNC — Redis broker + separate Worker + timeouts + config | MVP (M2) | Back-end | P0 - Critical | To do | Lucas | MVP-04 |
| SEC-AUTH | [Catalog 2pts] SEC-AUTH — Redirect allow-list, anti-replay, PKCE (Web+Mobile) & 429 | MVP (M2) | Security | P0 - Critical | To do | Gregwareeee | MVP-07, MVP-08 |
| SYS-SECRETS | [Catalog 1pt] SYS-SECRETS — Git secret scan + .env.example + 0 secret logs | MVP (M2) | Security | P0 - Critical | To do | Joseph | MVP-02 |
| FIN-06 | Complete documentation (README.md, HOWTOCONTRIBUTE.md, data model & hooks) | Final (M3) | Doc / Quality | P1 - High | To do | Lucas | MVP-04 |
| FIN-05 | WCAG 2.1 AA Accessibility Audit (Web + Mobile) & committed report | Final (M3) | Doc / Quality | P1 - High | To do | Jawed | MVP-18, MVP-19 |
| MVP-18 | Web Client: Visual Workflow Builder (Trigger, IF/ELSE Condition, REActions, {{ key }}) | MVP (M2) | Web | P0 - Critical | To do | Jawed | MVP-17 |
| FIN-04 | Internationalization i18n (≥ 2 languages FR/EN across full Web & Mobile flows) | Final (M3) | Web | P1 - High | To do | Jawed | MVP-18, MVP-19 |
| FIN-03 | OpenAPI v3 <-> Implementation conformance tests (routes & errors) | Final (M3) | Back-end | P0 - Critical | To do | Joseph | MVP-01 |
| MVP-12 | Service Connector: GitHub (OAuth2, Webhook/Polling PR & Issue, Create/Comment) | MVP (M2) | Back-end | P0 - Critical | In review | Lucas | MVP-09, MVP-11 |
| MVP-20 | Reproducible Android APK build in Docker Compose / CI | MVP (M2) | Infra / CI | P1 - High | To do | Joseph | MVP-02, MVP-19 |
| MVP-17 | Web Client: Auth (local + OIDC), Service subscriptions & Execution Dashboard | MVP (M2) | Web | P0 - Critical | To do | Jawed | MVP-01, MVP-07 |
| MVP-19 | Android Mobile Client: Dynamic server URL config, Auth & AREA Monitoring/Toggle | MVP (M2) | Mobile | P0 - Critical | To do | Gregwareeee | MVP-01, MVP-07 |
| MVP-16 | Service Connector: Google Workspace (OAuth2, Gmail New/Send, Calendar Event) | MVP (M2) | Back-end | P1 - High | To do | Joseph | MVP-09, MVP-11 |
| MVP-15 | Service Connector: Notion (OAuth2, New DB Item, Create DB Item) | MVP (M2) | Back-end | P1 - High | To do | Joseph | MVP-09, MVP-11 |
| MVP-13 | Service Connector: Discord (Bot Token/API, New Message, Send Message/Embed) | MVP (M2) | Back-end | P0 - Critical | In review | Lucas | MVP-11 |
| MVP-11 | Autonomous Hooks System (Polling + Webhooks + Redis/DB Deduplication) | MVP (M2) | Back-end | P0 - Critical | To do | Lucas | MVP-04, MVP-06 |
| MVP-10 | Secure Workflow Validator & Interpolator ({{ scope.key }}, zero eval) | MVP (M2) | Back-end | P0 - Critical | Done | Lucas | MVP-01 |
| MVP-14 | Service Connector: Jenkins (API Token/Webhook, Build/Deploy triggers, Trigger Build) | MVP (M2) | Back-end | P1 - High | To do | Joseph | MVP-11 |
| PLAN-05 | Finalize Front-end POC (Web + Android) & Notion Report | Plan (M1) | Web | P0 - Critical | To do | Jawed | None |
| MVP-09 | Delegated OAuth2 management (AES-256-GCM storage, refresh tokens, revocation) | MVP (M2) | Security | P0 - Critical | To do | Joseph | MVP-06 |
| MVP-07 | Local Auth (Register, Login, Account confirmation, JWT/Sessions) | MVP (M2) | Security | P0 - Critical | To do | Joseph | MVP-06 |
| MVP-06 | PostgreSQL DB Schema (Users, OIDC, OAuth2 AES-256-GCM, Workflows, Hooks, Logs) | MVP (M2) | Back-end | P0 - Critical | To do | Joseph | PLAN-03 |
| MVP-08 | OIDC SSO Login (Google / GitHub) + local account linking | MVP (M2) | Security | P0 - Critical | To do | Joseph | MVP-07 |
| PLAN-06 | Write Management Methodology, Tools & Complete Backlog | Plan (M1) | Doc / Quality | P0 - Critical | Done | Lucas | PLAN-04 |
| MVP-04 | E2E Workflow Engine (1 Trigger + ≥2 REActions + 1 Condition + Hooks) | MVP (M2) | Back-end | P0 - Critical | To do | Lucas | MVP-01, MVP-07, MVP-08, MVP-09 |
| FIN-02 | Final Demo Workflow (≥ 4 REActions) + SEC-* Evidence + Post-Mortem | Final (M3) | Doc / Quality | P0 - Critical | To do | Lucas | MVP-04 |
| PLAN-04 | Finalize Catalog Selection (D ≥ 8) + Architectural Questions (4 members) | Plan (M1) | Doc / Quality | P0 - Critical | Done | Lucas | None |
| MVP-02 | Set up Docker Compose + CI/CD (lint, tests, build, Android APK) | MVP (M2) | Infra / CI | P0 - Critical | To do | Joseph | PLAN-01, PLAN-02 |
| MVP-01 | Define OpenAPI v3 contract + Service Discovery schema (/about.json) | MVP (M2) | Back-end | P0 - Critical | Done | Lucas | PLAN-01, PLAN-03 |
| PLAN-03 | Write Tech Report & POC for Persistence & Token Security | Plan (M1) | Back-end | P0 - Critical | Done | Joseph | None |
| PLAN-02 | Write Tech Report & POC for Front-end (Web + Android) | Plan (M1) | Web | P0 - Critical | To do | Jawed | None |
| PLAN-01 | Write Tech Report & POC for Back-end | Plan (M1) | Back-end | P0 - Critical | Done | Lucas | None |
