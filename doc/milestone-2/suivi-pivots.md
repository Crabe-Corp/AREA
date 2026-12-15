# Plan Changes & Pivots Tracker (MVP)

> **Milestone 2 Requirement**: *A modified plan is not inferior to a frozen plan.* Document the **evidence** that caused the change and the **cost** of the decision.

| Date | Modified Item | Reason / Observed Evidence | Cost / Schedule Impact | Approved by |
|---|---|---|---|---|
| 2026-12-14 | Credentials management (`MVP-09` → n8n-style Named Multi-Credentials Vault) | Multi-provider `AI-NODE` (Gemini/Claude/OpenAI) and multi-environment Jenkins/Discord workflows require multiple named profiles per service; generic 2-field form caused `422` errors and broke Workflow Studio flow. See [pivot-credentials-n8n.md](../milestone-3/pivot-credentials-n8n.md). | +0.5 day (additive migration `0003_named_credentials`, `/api/v1/credentials` API, in-node selector & modal; 100% backward compatible) | Team |

