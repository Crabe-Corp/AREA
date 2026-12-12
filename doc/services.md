# 🔌 Services, Actions & REActions (S ≥ 5, A+R ≥ 10)

| Service | Auth | Status | Planned Actions (A) | Planned REActions (R) | Total A+R | Web | Mobile | Concrete Use Case |
|---|---|---|---|---|---|---|---|---|
| **Discord** | API Key (Bot Token) | Microservice (`services/discord`) | New message (`discord.new_message`) | Send message / Embed (`discord.send_message`) | 2 | ✅ | ✅ | Instantly notify the team (#ops / #releases) about a Jenkins build or GitHub PR, or trigger a job from Discord. |
| **GitHub** | OAuth2 / PAT | Microservice (`services/github`) | New PR (`github.pull_request_opened`), New Issue (`github.issue_created`) | Create Issue (`github.create_issue`), Comment PR/Issue (`github.comment_pr_or_issue`) | 4 | ✅ | ✅ | Trigger a Jenkins build when a PR is opened, or automatically open an Issue on CI failure. |
| **Schedule** | None (Internal) | In-process (`schedule_poller.py`) | Cron (`schedule.cron`), Interval (`schedule.interval`) | — | 2 | ✅ | ✅ | Run periodic healthchecks, digests, or scheduled jobs without an external trigger. |
| **Google Workspace** (`google`) | OAuth2 | Catalog (`catalog.py`) | New email (`google.new_email`) | Send email (`google.send_email`), Create event (`google.create_event`) | 3 | ✅ | ✅ | Send a summary email or schedule a review/release slot in Google Calendar after a Jenkins build or GitHub PR. |
| **Notion** | OAuth2 | Catalog (`catalog.py`) | New database item (`notion.new_database_item`) | Create database item (`notion.create_database_item`) | 2 | ✅ | ✅ | Automatically archive every GitHub PR or Jenkins build result (incident report / release) into a Notion database. |
| **Jenkins** | API Token / Webhook | Catalog (`catalog.py`) | Build finished (`jenkins.build_finished`), Deployment started (`jenkins.deployment_started`) | Trigger job (`jenkins.trigger_job`) | 3 | ✅ | ✅ | Trigger a Jenkins build on every GitHub PR and route the status (failure -> Discord alert + GitHub Issue + Notion entry + email; success -> notification + Calendar). |

---

## Detailed Service Sheets

### Google Workspace (Gmail / Calendar)

## 🔐 Authentication & Security
- **Type**: OAuth2 (Authorization Code + `refresh_token`), also usable with **OIDC** for user login.
- **Minimal scopes**: `gmail.readonly`, `gmail.send`, `calendar.events`.
- **Storage**: `access_token` and `refresh_token` encrypted at rest with **AES-256-GCM** (`SEC-CRYPTO`) in PostgreSQL.
## ⚡ Actions (Triggers)
- **`google.new_email` (Polling)**: queries `GET /gmail/v1/users/me/messages`. Deduplication via `message_id` stored in DB/Redis.
- **Published keys**: `{{ trigger.message_id }}`, `{{ trigger.from }}`, `{{ trigger.subject }}`, `{{ trigger.snippet }}`, `{{ trigger.received_at }}`.
## 🎯 REActions
- **`google.send_email`** (`POST /gmail/v1/users/me/messages/send`): parameters `to`, `subject`, `body` (with `{{ ... }}` interpolation).
- **`google.create_event`** (`POST /calendar/v3/calendars/primary/events`): parameters `summary`, `description`, `start_time`, `end_time`.
## 💡 Concrete Use Case
At the end of a CI/CD workflow (**Jenkins**), send an alert email via **Gmail** if the build fails, or automatically schedule a review/release slot in **Google Calendar** if the build succeeds.

---

### GitHub

## 🔐 Authentication & Security
- **Type**: OAuth2 (Authorization Code), also usable with **OIDC / OAuth Login** on the client side.
- **Minimal scopes**: `repo` (or `public_repo`), `read:user`.
- **Webhooks**: strict verification of the `X-Hub-Signature-256` (HMAC-SHA256) signature on the `POST /api/v1/webhooks/github/{hook_id}` endpoint.
## ⚡ Actions (Triggers)
- **`github.pull_request_opened` (Webhook + Polling fallback)**: triggered when a PR is opened or synchronized (`GET /repos/{owner}/{repo}/pulls`). Deduplication by `delivery_id` / `pr_id + head_sha`.
- **`github.issue_created` (Webhook + Polling fallback)**: triggered when an Issue is created or labeled.
- **Published keys**: `{{ trigger.repo }}`, `{{ trigger.number }}`, `{{ trigger.title }}`, `{{ trigger.author }}`, `{{ trigger.branch }}`, `{{ trigger.url }}`.
## 🎯 REActions
- **`github.create_issue`** (`POST /repos/{owner}/{repo}/issues`): parameters `owner`, `repo`, `title`, `body`, `labels`.
- **`github.comment_pr_or_issue`** (`POST /repos/{owner}/{repo}/issues/{number}/comments`): parameters `owner`, `repo`, `number`, `body`.
## 💡 Concrete Use Case
Whenever a new PR is opened on **GitHub**, trigger a **Jenkins** build, create a review entry in **Notion**, and notify **Discord**. If the Jenkins build fails, automatically open a `[CI] Build failed` Issue on GitHub.

---

### Notion

## 🔐 Authentication & Security
- **Type**: OAuth2 (Notion Public Integration, `Authorization Code` + `Basic` client credentials).
- **Storage**: `access_token` and `workspace_id` encrypted at rest with **AES-256-GCM** (`SEC-CRYPTO`).
## ⚡ Actions (Triggers)
- **`notion.new_database_item` (Polling)**: queries `POST /v1/databases/{database_id}/query` sorted by `created_time` descending. Deduplication by `page_id` + `created_time`.
- **Published keys**: `{{ trigger.page_id }}`, `{{ trigger.title }}`, `{{ trigger.status }}`, `{{ trigger.url }}`, `{{ trigger.created_at }}`.
## 🎯 REActions
- **`notion.create_database_item`** (`POST /v1/pages`): parameters `database_id`, `title`, `status`, `content` (supporting `{{ trigger.* }}` interpolation).
## 💡 Concrete Use Case
Automatically archive every **Jenkins** build result (incident report on failure, release log on success) or every new **GitHub** PR in a Notion database.

---

### Discord

## 🔐 Authentication & Security
- **Type**: Bot Token (`API Key`) / Webhook URL encrypted at rest (**AES-256-GCM**), with optional OAuth2 linking to identify the server/user.
- **Minimal permissions**: `Send Messages`, `Embed Links`, `Read Message History` on authorized channels.
## ⚡ Actions (Triggers)
- **`discord.new_message` (Polling / Gateway)**: detects a new message in a `channel_id` matching a prefix/keyword (e.g., `!deploy`, `!build`). Deduplication by `message_id`.
- **Published keys**: `{{ trigger.message_id }}`, `{{ trigger.content }}`, `{{ trigger.author }}`, `{{ trigger.channel_id }}`, `{{ trigger.created_at }}`.
## 🎯 REActions
- **`discord.send_message`** (`POST /api/v10/channels/{channel_id}/messages`): parameters `channel_id`, `content`, `embed_title`, `embed_color` (supporting `{{ ... }}` interpolation).
## 💡 Concrete Use Case
**ChatOps & Alerting**: send a red Embed to `#ops` when a **Jenkins** build fails (or green to `#releases` on success), and allow triggering a Jenkins job from Discord with `!deploy`.

---

### Jenkins

## 🔐 Authentication & Security
- **Type**: Jenkins `API Token` (`username:api_token` in Basic Auth) for REActions + shared secret / token for planned incoming webhooks (not yet exposed in `backend/src/routes/webhooks.py`, which currently handles GitHub webhooks).
- **Network security (`SEC-SSRF`)**: strict validation of the configured Jenkins server URL (blocking unauthorized private IP ranges / cloud metadata).
## ⚡ Actions (Triggers)
- **`jenkins.build_finished` (Webhook / Polling)**: triggered at the end of a job (`SUCCESS`, `FAILURE`, `ABORTED`) via Notification/Webhook plugin or polling `GET /job/{job}/lastBuild/api/json`. Deduplication by `job + build_number`.
- **`jenkins.deployment_started` (Webhook / Polling)**: triggered when a deployment job starts.
- **Published keys** (`catalog.py`): `{{ trigger.job }}`, `{{ trigger.build_number }}`, `{{ trigger.status }}`, `{{ trigger.duration }}`, `{{ trigger.url }}`.
## 🎯 REActions
- **`jenkins.trigger_job`** (`POST /job/{job}/build` or `/buildWithParameters`): parameters `job` and optional `parameters` (with Jenkins CSRF Crumb handling).

---

### Schedule (Internal)

## 🔐 Authentication & Security
- **Type**: None (in-process scheduler executed by `backend/src/hooks/schedule_poller.py`).
## ⚡ Actions (Triggers)
- **`schedule.cron` (Polling)**: fires on a standard 5-field cron expression (`cron`, optional `timezone`).
- **`schedule.interval` (Polling)**: fires every `interval_seconds` seconds.
- **Published keys**: `{{ trigger.fired_at }}`, `{{ trigger.tick_id }}` (plus `{{ trigger.cron }}` or `{{ trigger.interval_seconds }}`).
## 💡 Concrete Use Case (Flagship 4-REAction Workflow)
When `jenkins.build_finished` triggers: if `{{ trigger.status }} == "FAILURE"` → **Discord** `#ops` alert + **GitHub** Issue creation + **Notion** incident entry + **Gmail** email; otherwise → **Discord** `#releases` notification + **Notion** log + **Google Calendar** milestone.

---
