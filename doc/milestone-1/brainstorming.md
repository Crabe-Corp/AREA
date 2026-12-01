# Brainstorming — Technical Choices, Connections & Questions

> **Collaborative working document (Lucas, Joseph, Grégoire, Jawed)**
> Goal: Raise our questions, debate technical leads, and lock in our choices before writing the 3 final reports for **Milestone 1 (Plan)**.
---
## 1. 🔌 Choice of Connections & Services (`S ≥ 5`, `A+R ≥ 10`, min. 3 OAuth2)
### Initial leads
- **Google Workspace** (OAuth2): Gmail, Drive, Calendar — *Which Actions / REActions exactly?*
- **Microsoft Suite** (OAuth2): Outlook, OneDrive, Teams — *Azure App Registration / permissions complexity?*
### Other leads to explore (fill up to S ≥ 5)

| Candidate Service | Auth | Action Ideas (A) | REAction Ideas (R) | Reliability / API Notes |
|---|---|---|---|---|
| **GitHub** | OAuth2 | New PR / Issue / Push | Create an Issue / Comment | Very reliable native webhooks |
| **Discord** | OAuth2 / Bot | New message / Reaction | Send a message / Embed | Easy to test in live demo |
| **Notion** | OAuth2 | New page in database | Create a page / Append block | Very visual during defense |
| **Timer / Scheduler** | Internal | Every X min / Cron | — | Zero external dependency (stable) |
| **Webhook / HTTP** | Internal / Key | Receive HTTP request | Outbound HTTP call | Useful if paired with `SEC-SSRF` |

### ❓ Questions to decide on services
- Which **flagship workflow with ≥ 4 REActions** do we want to demonstrate at the Final (a real time-saving use case)?
- Which services support **true webhooks** vs **polling**?
- Are all our chosen services **100% usable on BOTH Web AND Mobile** (reminder: quotas are calculated on the least complete client)?
---
## 2. 🧱 Tech Stack Questions
### ⚙️ Back-end (Application Server)
- **Considered candidates**: ***Python (FastAPI)***
- **Points of debate**:
	- Automatic generation + strict validation of **OpenAPI v3**?
	- Ease of **OIDC** (login) + **OAuth2** (delegation & refresh tokens)?
	- Execution of **hooks in the background** (separate worker, cron, queue)?
	- Who knows what in the team?
### 🖥️ Web Front-end & 📱 Android Mobile
- **Web (Builder only on Web)**: *[E.g.: React + Vite / Vue / Svelte]* — Node-based canvas (e.g., React Flow) or step-by-step wizard?
- **Android Mobile**: ***Flutter*** — How to guarantee **reproducible APK builds** via Docker Compose / CI?
- **Common points**:
	- How to share types from the **OpenAPI** spec?
	- Which **2 languages (i18n)** to choose (e.g., FR / EN) and how to structure translation files?
	- Which tools to validate **WCAG 2.1 AA** from the start?
---
## 3. 🧩 Choice of Additional Requirements (`D ≥ 8`)
> Reminder: Choose **outside your comfort zone** and distribute across multiple domains (`ENG`, `SEC`, `SYS`, `AI`).
- **Possible combinations (examples for D ≥ 8)**:
	- *Engineering / Security*: `ENG-ASYNC` (3) + `SEC-AUTH` (2) + `SEC-CRYPTO` (2) + `SYS-SECRETS` (1) = **8 pts**
	- *Resilience / Ops*: `ENG-RETRY` (2) + `ENG-EXT` (2) + `SYS-OBS` (3) + `SYS-HEALTH` (1) = **8 pts**
	- *AI / Security*: `AI-NODE` (3) + `AI-GUARD` (2) + `SEC-SSRF` (2) + `AI-PROMPT` (1) = **8 pts**
- **Our ideas & tentative distribution**:
	- Lucas: *[Considered requirement + why]*
	- Joseph: *[Considered requirement + why]*
	- Grégoire: *[Considered requirement + why]*
	- Jawed: *[Considered requirement + why]*
---
## 4. ❓ Individual Architectural Questions (Draft)
- **Lucas**: *[Technical question lead...]*
- **Joseph**: *[Technical question lead...]*
- **Grégoire**: *[Technical question lead...]*
- **Jawed**: *[Technical question lead...]*
