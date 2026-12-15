# ✅ Backlog & Tasks (Plan / MVP / Final)

> Synchronized with Notion (`Backlog & Tâches`) on **2026-12-14**.

| ID | Task | Milestone | Sprint | Track | Priority | Status | Assignee | Dependencies |
|---|---|---|---|---|---|---|---|---|
| PLAN-01 | Rédiger Rapport Techno & POC Back-end | Plan (M1) | S1 (Plan) | Back-end | P0 - Critical | Done | Lucas | Aucune |
| PLAN-02 | Rédiger Rapport Techno & POC Front-end (Web + Android) | Plan (M1) | S1 (Plan) | Web | P0 - Critical | Done | Jawed | Aucune |
| PLAN-03 | Rédiger Rapport Techno & POC Persistance & Sécurité Tokens | Plan (M1) | S1 (Plan) | Back-end | P0 - Critical | Done | Joseph | Aucune |
| PLAN-04 | Arrêter sélection Catalogue (D ≥ 8) + Questions Architecturales (4 membres) | Plan (M1) | S1 (Plan) | Doc / Quality | P0 - Critical | Done | Lucas | Aucune |
| PLAN-05 | Finaliser POC Front-end (Web + Android) & Rapport Notion | Plan (M1) | S1 (Plan) | Web | P0 - Critical | Done | Jawed | Aucune |
| PLAN-06 | Rédiger Méthode de gestion, Outils & Backlog complet | Plan (M1) | S1 (Plan) | Doc / Quality | P0 - Critical | Done | Lucas | PLAN-04 |
| ENG-ASYNC | [Catalogue 3pts] ENG-ASYNC — Broker Redis + Worker séparé + timeouts + config | MVP (M2) | S4 (MVP - Deadline) | Back-end | P0 - Critical | Done | Lucas | MVP-04 |
| ENG-EXT | [Catalogue 2pts] ENG-EXT — Interface nœuds extensible + HOWTOCONTRIBUTE + /about.json | MVP (M2) | S4 (MVP - Deadline) | Back-end | P1 - High | Done | Lucas | MVP-01, MVP-04 |
| MVP-01 | Définir contrat OpenAPI v3 + schéma Service Discovery (/about.json) | MVP (M2) | S2 (MVP) | Back-end | P0 - Critical | Done | Lucas | PLAN-01, PLAN-03 |
| MVP-02 | Mettre en place Docker Compose + CI/CD (lint, tests, build, APK Android) | MVP (M2) | S2 (MVP) | Infra / CI | P0 - Critical | Done | Joseph | PLAN-01, PLAN-02 |
| MVP-04 | Moteur de workflow E2E (1 Trigger + ≥2 REActions + 1 Condition + Hooks) | MVP (M2) | S3 (MVP) | Back-end | P0 - Critical | Done | Lucas | MVP-01, MVP-07, MVP-08, MVP-09 |
| MVP-06 | Modèle BDD PostgreSQL (Users, OIDC, OAuth2 AES-256-GCM, Workflows, Hooks, Logs) | MVP (M2) | S2 (MVP) | Back-end | P0 - Critical | Done | Lucas | PLAN-03 |
| MVP-07 | Auth locale (Register, Login, Confirmation compte, JWT/Sessions) | MVP (M2) | S2 (MVP) | Security | P0 - Critical | Done | Joseph | MVP-06 |
| MVP-08 | Connexion SSO OIDC (Google / GitHub) + liaison compte local | MVP (M2) | S3 (MVP) | Security | P0 - Critical | Done | Joseph | MVP-07 |
| MVP-09 | Gestion OAuth2 déléguée (stockage AES-256-GCM, refresh tokens, révocation) | MVP (M2) | S3 (MVP) | Security | P0 - Critical | Done | Joseph | MVP-06 |
| MVP-10 | Workflow Validator & Interpolator sécurisé ({{ scope.key }}, zéro eval) | MVP (M2) | S2 (MVP) | Back-end | P0 - Critical | Done | Lucas | MVP-01 |
| MVP-11 | Système de Hooks autonomes (Polling + Webhooks + Déduplication Redis/DB) | MVP (M2) | S3 (MVP) | Back-end | P0 - Critical | Done | Lucas | MVP-04, MVP-06 |
| MVP-12 | Connecteur Service : GitHub (OAuth2, Webhook/Polling PR & Issue, Create/Comment) | MVP (M2) | S2 (MVP) | Back-end | P0 - Critical | Done | Lucas | MVP-09, MVP-11 |
| MVP-13 | Connecteur Service : Discord (Bot Token/API, New Message, Send Message/Embed) | MVP (M2) | S2 (MVP) | Back-end | P0 - Critical | Done | Lucas | MVP-11 |
| MVP-17 | Client Web : Auth (local + OIDC), abonnements Services & Dashboard exécutions | MVP (M2) | S3 (MVP) | Web | P0 - Critical | Done | Jawed | MVP-01, MVP-07 |
| MVP-18 | Client Web : Workflow Builder visuel (Trigger, Condition IF/ELSE, REActions, {{ key }}) | MVP (M2) | S4 (MVP - Deadline) | Web | P0 - Critical | Done | Jawed | MVP-17 |
| MVP-19 | Client Mobile Android : Config URL serveur dynamique, Auth & Monitoring/Toggle AREA | MVP (M2) | S3 (MVP) | Mobile | P0 - Critical | Done | Gregwareeee | MVP-01, MVP-07 |
| MVP-20 | Build APK Android reproductible dans Docker Compose / CI | MVP (M2) | S4 (MVP - Deadline) | Infra / CI | P1 - High | Done | Joseph | MVP-02, MVP-19 |
| SEC-AUTH | [Catalogue 2pts] SEC-AUTH — Allow-list redirect, anti-replay, PKCE (Web+Mobile) & 429 | MVP (M2) | S4 (MVP - Deadline) | Security | P0 - Critical | Done | Gregwareeee | MVP-07, MVP-08 |
| SEC-CRYPTO | [Catalogue 2pts] SEC-CRYPTO — Chiffrement AES-256-GCM tokens + preuve tamper | MVP (M2) | S3 (MVP) | Security | P0 - Critical | Done | Joseph | MVP-06 |
| SYS-HEALTH | [Catalogue 1pt] SYS-HEALTH — Endpoint /health (< 1s) DB/Auth/Worker | MVP (M2) | S3 (MVP) | Infra / CI | P0 - Critical | Done | Jawed | MVP-02, MVP-06 |
| SYS-SECRETS | [Catalogue 1pt] SYS-SECRETS — Scan secrets Git + .env.example + 0 secret logs | MVP (M2) | S2 (MVP) | Security | P0 - Critical | Done | Joseph | MVP-02 |
| AI-EVAL | [Catalogue 2pts] AI-EVAL — Jeu labellisé ≥15 ex. + métrique reproductible + 2 mesures | Final (M3) | S7 (Final) | Doc / Quality | P1 - High | To do | Gregwareeee | AI-NODE |
| AI-GUARD | [Catalogue 2pts] AI-GUARD — Corpus ≥20 payloads + masquage PII réversible | Final (M3) | S6 (Final) | Security | P1 - High | To do | Lucas | MVP-10 |
| AI-NODE | [Catalogue 3pts] AI-NODE — Nœud LLM abstrait + mode déterministe + cache + dry-run | Final (M3) | S5 (Final) | Back-end | P1 - High | In review | Lucas | MVP-10 |
| ENG-ADMIN | [Catalogue 2pts] ENG-ADMIN — Espace admin (inspect/disable users & services + audit) | Final (M3) | S5 (Final) | Back-end | P1 - High | To do | Jawed | MVP-07, MVP-17 |
| ENG-TEMPLATES | [Catalogue 3pts] ENG-TEMPLATES — Export/import templates portables sans tokens | Final (M3) | S5 (Final) | Web | P1 - High | To do | Jawed | MVP-18 |
| FIN-02 | Workflow Démo Final (≥ 4 REActions) + Preuves SEC-* + Post-Mortem | Final (M3) | S8 (Final - Deadline) | Doc / Quality | P0 - Critical | To do | Lucas | MVP-04 |
| FIN-03 | Tests de conformité OpenAPI v3 <-> Implémentation (routes & erreurs) | Final (M3) | S7 (Final) | Back-end | P0 - Critical | To do | Joseph | MVP-01 |
| FIN-04 | Internationalisation i18n (≥ 2 langues FR/EN sur parcours complet Web & Mobile) | Final (M3) | S7 (Final) | Web | P1 - High | Done | Jawed | MVP-18, MVP-19 |
| FIN-05 | Audit Accessibilité WCAG 2.1 AA (Web + Mobile) & rapport commité | Final (M3) | S8 (Final - Deadline) | Doc / Quality | P1 - High | To do | Jawed | MVP-18, MVP-19 |
| FIN-06 | Documentation complète (README.md, HOWTOCONTRIBUTE.md, modèle données & hooks) | Final (M3) | S8 (Final - Deadline) | Doc / Quality | P1 - High | To do | Lucas | MVP-04 |
| MVP-14 | Connecteur Service : Jenkins (API Token/Webhook, Build/Deploy triggers, Trigger Build) | Final (M3) | S3 (MVP) | Back-end | P1 - High | In review | Lucas | MVP-11 |
| MVP-15 | Connecteur Service : Notion (OAuth2, New DB Item, Create DB Item) | Final (M3) | S2 (MVP) | Back-end | P1 - High | To do | Joseph | MVP-09, MVP-11 |
| MVP-16 | Connecteur Service : Google Workspace (OAuth2, Gmail New/Send, Calendar Event) | Final (M3) | S3 (MVP) | Back-end | P1 - High | To do | Joseph | MVP-09, MVP-11 |
| SEC-GDPR | [Catalogue 2pts] SEC-GDPR — Inventaire données + export JSON Web + DELETE /me | Final (M3) | S6 (Final) | Security | P1 - High | To do | Gregwareeee | MVP-06, MVP-17 |
| SEC-SSRF | [Catalogue 2pts] SEC-SSRF — Blocage IPs privées/loopback + DNS rebinding + logs | Final (M3) | S5 (Final) | Security | P1 - High | To do | Gregwareeee | MVP-14 |
| SEC-THREAT | [Catalogue 3pts] SEC-THREAT — Threat model STRIDE + replay attaque + 2 détections | Final (M3) | S7 (Final) | Security | P1 - High | To do | Gregwareeee | SEC-SSRF, SEC-AUTH |
| SYS-BACKUP | [Catalogue 2pts] SYS-BACKUP — Backups pg_dump horodatés + restore 1 commande | Final (M3) | S5 (Final) | Infra / CI | P1 - High | To do | Joseph | MVP-06 |
| SYS-K8S | [Catalogue 3pts] SYS-K8S — Manifests K8s + multi-réplicas + cluster démo | Final (M3) | S6 (Final) | Infra / CI | P1 - High | To do | Joseph | MVP-02 |
| SYS-OBS | [Catalogue 3pts] SYS-OBS — Logs immuables + métriques Prometheus + Grafana + vue Web | Final (M3) | S6 (Final) | Infra / CI | P1 - High | In review | Jawed | MVP-04, MVP-06 |
| SYS-RELEASE | [Catalogue 2pts] SYS-RELEASE — Images taguées SHA + Release APK + rollback auto | Final (M3) | S7 (Final) | Infra / CI | P1 - High | To do | Joseph | MVP-02, MVP-20 |
