# AI-NODE — Autonomous Multi-Provider LLM Node (3 pts)

## Overview

The `ai` connector (`backend/src/connectors/ai.py` + `backend/src/ai/`) integrates autonomous LLM steps directly into AREA workflows and `{{ step_id.key }}` interpolation without modifying the core workflow engine (`ENG-EXT`).

### Supported Providers (behind `ILLMProvider`)
- **Offline Deterministic (`deterministic`)**: 100% reproducible offline execution with zero outbound HTTP calls (switchable via `AI_MODE=deterministic` or `AI_MODE=real`).
- **Google Gemini (`gemini`)**: `POST /v1beta/models/{model}:generateContent` (`x-goog-api-key`).
- **Claude / Anthropic (`anthropic`)**: `POST /v1/messages` (`x-api-key`, `anthropic-version: 2023-06-01`).
- **ChatGPT / OpenAI (`openai`)**: `POST /v1/chat/completions` (`Authorization: Bearer`).
- **OpenAI-Compatible (`openai_compatible`)**: Groq, Mistral, OpenRouter, Ollama, vLLM via custom `base_url`.

---

## Token & Credential Security (`SEC-CRYPTO`)

- **Per-user keys only**: LLM API keys are **never** stored in server `.env` files. Each user configures their own provider & API key in **Services → AI (LLM)**, encrypted at rest with **AES-256-GCM** in `oauth_tokens`.
- **Zero secret leaks**: User API keys are registered in `WorkflowRunner`'s secret scrubber, redacted as `***REDACTED***` in dry-run previews, and never included in upstream error messages or Redis keys.

---

## Bounded Costs, Cache & Dry-Run

| Env Variable | Default | Purpose |
|---|---|---|
| `AI_MODE` | `real` | Switch between `real` HTTP providers and offline `deterministic` mode |
| `AI_MAX_INPUT_CHARS` | `8000` | Rejects oversized prompts with HTTP `413` (`AI_INPUT_TOO_LARGE`) |
| `AI_MAX_OUTPUT_TOKENS` | `512` | Caps `max_tokens` sent to any provider |
| `AI_TIMEOUT_SEC` | `15.0` | Upper bound on upstream LLM HTTP timeout |
| `AI_DAILY_QUOTA_PER_USER` | `50` | Daily per-user call cap (HTTP `429` `AI_QUOTA_EXCEEDED` when exceeded) |
| `AI_CACHE_TTL_SEC` | `3600` | SHA-256 prompt/model/output_keys cache avoiding duplicate outbound calls |

- **Dry-run mode**: Passing `dry_run: true` (in node config or `POST /api/v1/workflows/{id}/dry-run`) returns `request_preview` (endpoint, redacted headers, request body) without sending any outbound HTTP call or consuming quota.
- **Per-instance published keys**: Declaring `output_keys: ["summary", "severity"]` on an `ai.generate` node exposes `{{ step_1.summary }}` and `{{ step_1.severity }}` to downstream nodes; referencing any undeclared key is rejected on save (`422`).

---

## Documented Use Cases

### Use Case 1 — Automated CI Incident Triage (Jenkins → AI → Discord)
1. **Trigger**: `jenkins.build_failed` on `TEST/deploy_job`
2. **REAction 1 (`ai_triage`)**: `ai.generate` with `prompt: "Analyze failed build #{{ trigger.build_number }} on {{ trigger.job }}"`, `output_keys: ["summary", "severity"]`
3. **REAction 2 (`alert`)**: `discord.send_message` with `content: "[{{ ai_triage.severity }}] {{ ai_triage.summary }}"`

### Use Case 2 — PR Risk Classification (GitHub → AI → Condition → GitHub Comment)
1. **Trigger**: `github.pull_request_opened`
2. **REAction 1 (`ai_classify`)**: `ai.classify` with `text: "{{ trigger.title }}"`, `categories: ["security", "feature", "chore"]`
3. **REAction 2 (`comment`)**: `github.comment_pr_or_issue` with `body: "Automated triage: **{{ ai_classify.category }}** — {{ ai_classify.reason }}"`
