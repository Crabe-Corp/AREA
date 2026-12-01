# Architecture & Technical Decisions (Common Base)

> List of major architectural areas to decide, document, and defend before the jury.
---
## 1. Key Common Base Decisions
### 🐳 Container Architecture (Docker Compose)
- Service breakdown (Application Server, Web Client, DB, Worker/Redis if applicable, Android APK Builder).
- Locally exposed ports, environment variables (`.env.example`), reproducible build/start command.
- Production of the installable Android APK.
### 📜 API Contract & Service Discovery
- Format of the discovery endpoint (`/about.json` or equivalent) exposing Services, Actions, REActions, and parameters.
- Automated OpenAPI v3 ↔ implementation validation (blocking CI tests in case of drift).
### 🔐 Security & Authentication (OIDC vs OAuth2)
- **OIDC** (*who the user is*): linking an external identity to a local account.
- **OAuth2** (*what the app is authorized to do*): lifecycle of delegated credentials for autonomous hooks (storage, refresh, revocation).
### ⚙️ Workflow & Hook Semantics
- Structural validation on save (are empty branches allowed or not?, declared published keys).
- Deterministic handling of missing values at runtime during `{{ node.key }}` substitution.
- Action detection strategy (scheduled polling vs webhooks) and event **deduplication** mechanism.
---
## 2. ADR (Architecture Decision Record) Template
> Duplicate for each major decision (mandatory if `ENG-ADR` is selected).
### ADR-00X: [Decision Title]
- **Date**: YYYY-MM-DD \| **Status**: Proposed / Accepted / Superseded by ADR-00Y
- **Author(s)**: [Member(s)]
- **Context**: What technical problem do we need to solve and what are the constraints?
- **Considered Alternatives**:
	1. Option A (rejected for this project because...)
	2. Option B (rejected for this project because...)
	3. Option C (selected)
- **Decision**: What we choose and why.
- **Consequences & Trade-offs**: Positive impacts, accepted costs, residual risks.
---
## 💡 Best Practices & Architectural Leads (Team Notes)
- Scalability & Infra: Resource scaling based on user count (Docker & Kubernetes → SYS-K8S) + Database cache.
- Security & Auth: Google, GitHub, Microsoft logins + local system; 2FA, Roles, and Rate limiting (→ SEC-AUTH).
- API Contract: Same documented API calls (OpenAPI) for the Web Front-end (Jawed) and Flutter Mobile (Grégoire).
- Quality & CI/CD: Coding style checker, dependency/tool update alerts in CI (→ SEC-DEPS), and test-driven development (errors, roles, API).
- Observability & Logs: Critical action logs + global debug/errors, notification system, 1-year log retention (→ SYS-OBS).
- Documentation: Document step by step and diagram the core operational pillars of AREA.
<embed src="https://viewer.diagrams.net/?border=0&tags=%7B%7D&lightbox=1&highlight=0000ff&edit=_blank&layers=1&nav=1&title=AREA.drawio&dark=auto#Uhttps%3A%2F%2Fdrive.google.com%2Fuc%3Fid%3D1S4Z7WHvy73koew8t7K8Xvkwi6pzDSXk-%26export%3Ddownload"></embed>
