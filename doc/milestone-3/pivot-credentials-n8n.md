# Architectural & UX Pivot — Named Multi-Credentials Vault (n8n-Style)

- **Date**: 2026-12-14
- **Status**: Accepted & Implemented (`feature/web/n8n-credentials`)
- **Related Milestones**: Milestone 2 (MVP) → Milestone 3 (Final)
- **Related Features**: `MVP-09`, `SEC-CRYPTO`, `MVP-14` (Jenkins), `AI-NODE` (3 pts)

---

## 1. Initial Plan & Limitations Observed

In Milestone 1 and Milestone 2 (`MVP-09`), external service credentials were modeled as **one active credential per `(user_id, service_id)`**:

- Saving credentials via `POST /api/v1/services/{service}/credentials` automatically revoked every previous token for that service.
- Credentials could only be configured from the **Services** tab, outside the **Workflow Studio**.
- Workflow nodes (`TriggerSpec` / `ReactionSpec`) had no `credential_id` reference; every node implicitly used the user's single latest token for that service.

### Observed Evidence Triggering the Pivot

1. **Multi-Provider AI (`AI-NODE`)**: A single user legitimately needs multiple LLM profiles simultaneously (e.g., *Gemini Perso* for fast summaries and *Claude Work* or *Groq* for complex triage) and must pick which profile each `ai.generate` node uses.
2. **Multi-Environment CI/CD (`MVP-14` Jenkins & Discord)**: A user may connect multiple Jenkins instances (*Jenkins Prod* vs *Jenkins Staging*) or multiple Discord webhooks (`#ops` vs `#releases`) across different workflows.
3. **Workflow Studio Friction & Late `422` Errors**: Leaving the Workflow Studio to configure a service broke editing flow, and a generic 2-field form (`api_token`, `base_url`) caused live `422` failures on Jenkins (`username` missing) until preflight/polling ran.

---

## 2. Decision — n8n-Style Named Multi-Credentials

We pivoted to a **Named Multi-Credentials Vault** inspired by n8n:

- **Database (`0003_named_credentials`)**: Non-destructive migration adding `label` (default `'Default'`) and non-sensitive `metadata` JSONB (`provider`, `model`, `username`, `base_url` — never secrets) to `oauth_tokens`. Existing tokens remain 100% valid.
- **Dedicated Vault API (`/api/v1/credentials`)**:
  - `GET /api/v1/credentials` (optional `?service=...`) — lists active named profiles with non-sensitive metadata only.
  - `POST /api/v1/credentials` — creates a new AES-256-GCM encrypted profile **without** revoking sibling profiles.
  - `PATCH /api/v1/credentials/{id}` — renames label and/or rotates encrypted secrets.
  - `DELETE /api/v1/credentials/{id}` — revokes a single profile.
  - `POST /api/v1/credentials/{id}/test` — tests the stored profile live against its target connector.
- **Per-Node Binding (`credential_id`)**: Optional `credential_id: UUID | None` on `TriggerSpec` and `ReactionSpec`, resolved by `PostgresCredentialProvider.get_credentials(user_id, service, credential_id=...)` with strict anti-IDOR filtering (`user_id == current_user.id`) and automatic fallback to the latest active credential when omitted.
- **Frontend UX**:
  - **Credentials Vault** in `ServicesView` (named cards, live **Test**, **Edit**, **Delete**, **`+ New credential`**).
  - **Schema-driven `CredentialModal`** showing only the exact required fields per service (`ai`, `jenkins`, `discord`, `github`, etc.) with secret visibility toggle.
  - **In-Node Credential Selector** inside every Trigger & REAction inspector in `WorkflowStudioView`, with a **`+ Nouveau`** button that creates and auto-selects a credential without leaving the graph.

---

## 3. Rejected Alternatives

| Alternative | Why Rejected |
|---|---|
| Keep 1 credential per `(user, service)` | Blocks multi-provider `AI-NODE` workflows and multi-environment Jenkins/Discord setups. |
| Store API keys directly inside workflow `config` JSON | Violates `SEC-CRYPTO` (tokens would sit in `areas.reactions` JSONB and leak on `ENG-TEMPLATES` export). |
| Separate `credentials` table duplicating `oauth_tokens` | Unnecessary schema duplication and complex dual-path decryption; extending `oauth_tokens` keeps a single `SEC-CRYPTO` AES-256-GCM source of truth. |

---

## 4. Cost, Impact & Security Invariants

- **Implementation cost**: ~0.5 day (1 additive Alembic migration, 1 FastAPI router, 1 reusable modal component, ~120 lines in `WorkflowStudioView`).
- **Backward compatibility**: 100% — existing workflows without `credential_id` continue resolving the latest active credential, and legacy `POST /api/v1/services/{service}/credentials` remains functional.
- **Security (`SEC-CRYPTO` / Anti-IDOR)**:
  - Secrets remain encrypted at rest with AES-256-GCM (`aad = "{user_id}:{service}"`).
  - Only whitelisted non-sensitive display hints (`provider`, `model`, `username`, `base_url`) are stored in `metadata`.
  - Every CRUD, test, and runtime lookup enforces `OAuthToken.user_id == current_user.id`.
