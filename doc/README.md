# AREA — Project Hub (Epitech Tek3)

> **Project**: Automation software suite (IFTTT / Zapier style) composed of an **Application Server**, a **Web Client**, and an **Android Mobile Client**.
> **Team (M = 4)**: **Lucas**, **Joseph**, **Grégoire**, **Jawed**
---
## 🎯 Official Subject Quotas (M = 4)

| Metric | Formula | Minimum Target | Notes |
|---|---|---|---|
| **Services (S)** | `S ≥ 1 + M` | **≥ 5 services** | At least **3** with **OAuth2** delegation |
| **Actions + REActions** | `A + R ≥ 2 × M + 2` | **≥ 10** | Measured on the **least complete client** (Web vs Mobile) |
| **Catalog (D)** | `D ≥ 2 × M` | **≥ 8 points** | Out of comfort zone, multi-domain (`ENG`, `SEC`, `SYS`, `AI`) |

> ⚠️ **Golden Rule**: *Quality \>\> Quantity*. An unfinished feature or one that cannot be demonstrated live counts for **0**. Each member must be able to defend an individual **architectural decision** during the final defense.
---
## 🗓️ The 3 Milestones
- **Milestone 1 — Plan (D+7)**: 3 Tech & POC reports (Front-end, Back-end, Persistence), catalog selection (`D ≥ 8`), individual architectural question per member, task breakdown, methodology & tooling.
- **Milestone 2 — Minimum Viable Product (W+4)**: Docker Compose deployment + Android APK, 1 end-to-end workflow (1 Trigger + ≥ 2 REActions + 1 Condition), initial technical documentation, ≥ 1/3 of catalog points observable, CI/CD (linter + tests + build), OpenAPI v3 served.
- **Milestone 3 — Final Product**: Complete product, demo workflow ≥ 4 REActions, WCAG 2.1 AA audit, i18n (≥ 2 languages), `README.md` + `HOWTOCONTRIBUTE.md`, `SEC-*` evidence, post-mortem, individual defense.
---
## 🛠️ Management Methodology, Tools & Conventions
- **Methodology — Scrumban (Scrum + Kanban):** 1 one-week sprint, 1 three-week sprint, and 1 four-week sprint across the 8-week project (23/11/2026 → 17/01/2027), aligned with the 3 milestones/defenses (Plan W1 → defense 01/12; MVP W2–W4 → defense 18/12; Final W5–W8 → submission 17/01 & defense 18/01) with continuous Kanban tracking (To do → In progress → In review → Done). Ceremonies: sprint planning every Monday at the start of each sprint (prioritization, assignment, dependencies), Wednesday/Friday syncs on Discord, and retrospective after each defense.
- **Tracking & Communication Tools:** Notion (single source of truth: this Hub, tech reports/ADRs, ordered backlog with sprints/deadlines/dependencies, service tracking, and individual sheets) + GitHub Crabe-Corp/AREA (source code, Pull Requests linked to backlog IDs, GitHub Actions) + Discord (synchronous communication by track and CI alerts).
- **Git Convention:** protected branches `main` (stable/demo) and `dev` (integration); working branches prefixed with `feat/`, `fix/`, `poc/`, `docs/`; Conventional Commits (`feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `ci:`); Pull Request into `dev` with mandatory review from at least 1 peer and green CI before merge.
- **CI/CD (GitHub Actions):** on every PR/push: automatic execution of linters (`ruff` Python, `eslint` Web, `dart analyze` Flutter), unit & API tests (`pytest`, client tests), OpenAPI v3 contract validation, secrets & dependency scanning (`SEC-DEPS` / `SYS-SECRETS`), then Docker Compose & Android APK build.
---
## 📂 Workspace Navigation
The databases and sub-pages below centralize all preparation for **Milestone 1 (Plan)**, **MVP**, and **Final**.
### 🗄️ Databases (Tracking & Quotas)
> 📋 **Active Kanban**: [Kanban - Additional Features (D ≥ 8)](milestone-1/catalogue-additional-features.md#-kanban--additional-features-d--8) *and* [Detailed Catalog & Criteria](milestone-1/catalogue-additional-features.md)
- [🔌 Services, Actions & REActions (S ≥ 5, A+R ≥ 10)](services.md)
- [👥 Team & Individual Defense](equipe.md)
- [✅ Backlog & Tasks (Plan / MVP / Final)](backlog.md)
---
### 📁 Folders & Documentation
- [Milestone 3 — Final Product & Defense](milestone-3/README.md)
- [Milestone 2 — Minimum Viable Product (W+4)](milestone-2/README.md)
- [Milestone 1 — Plan (D+7)](milestone-1/README.md)
---
### 📎 Official Subject Files
- [area-project.pdf](../area-project.pdf)
- [area-additional_features.pdf](../area-additional_features.pdf)
- [area-security_evidence.pdf](../area-security_evidence.pdf)
