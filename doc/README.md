# AREA — Project Hub (Epitech Tek3)

> **Project**: Automation software suite (IFTTT / Zapier style) composed of an **Application Server**, a **Web Client**, and an **Android Mobile Client**.
> **Team (M = 4)**: **Lucas**, **Joseph**, **Grégoire**, **Jawed**
---
## 🎯 Official Subject Quotas (M = 4)
<table header-row="true">
<tr>
<td>Metric</td>
<td>Formula</td>
<td>Minimum Target</td>
<td>Notes</td>
</tr>
<tr>
<td>**Services (S)**</td>
<td>`S ≥ 1 + M`</td>
<td>**≥ 5 services**</td>
<td>At least **3** with **OAuth2** delegation</td>
</tr>
<tr>
<td>**Actions + REActions**</td>
<td>`A + R ≥ 2 × M + 2`</td>
<td>**≥ 10**</td>
<td>Measured on the **least complete client** (Web vs Mobile)</td>
</tr>
<tr>
<td>**Catalog (D)**</td>
<td>`D ≥ 2 × M`</td>
<td>**≥ 8 points**</td>
<td>Out of comfort zone, multi-domain (`ENG`, `SEC`, `SYS`, `AI`)</td>
</tr>
</table>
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
<callout icon="💡">
	📋 **Active Kanban**: [Kanban - Additional Features (D ≥ 8)](https://app.notion.com/p/423e09474cd7816581ccc26a4862942f) *and *[Detailed Catalog & Criteria](/p/423e09474cd781798b9de417221392d1?pvs=25)
</callout>
<database url="https://app.notion.com/p/421e09474cd7815195c1ce747d484721" inline="false" data-source-url="collection://421e0947-4cd7-8148-8830-000b9c9bd52c">🔌 Services, Actions & REActions (S ≥ 5, A+R ≥ 10)</database>
<database url="https://app.notion.com/p/421e09474cd781d8bd91ed3f809238c0" inline="false" data-source-url="collection://421e0947-4cd7-8113-b139-000b002874f4">👥 Team & Individual Defense</database>
<database url="https://app.notion.com/p/421e09474cd781079894c71fd85d697f" inline="false" data-source-url="collection://421e0947-4cd7-8172-8bad-000b4cfda974">✅ Backlog & Tasks (Plan / MVP / Final)</database>
---
### 📁 Folders & Documentation
**Milestone 3 — Final Product & Defense**
**Milestone 2 — Minimum Viable Product (W+4)**
**Milestone 1 — Plan (D+7)**
---
### 📎 Official Subject Files
- `area-project.pdf`
- `area-additional_features.pdf`
- `area-security_evidence.pdf`
mvp=create_an_area_end_to_end+docker_running_web_and_mobile+1_action_1_reaction
