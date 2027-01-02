# AI-GUARD — Prompt-Injection Detection & Reversible PII Masking

## Overview

`AI-GUARD` hardens the `AI-NODE` workflow reaction (`backend/src/connectors/ai.py`) and execution log persistence against prompt-injection attacks and plaintext PII leakage.

### Architecture

- **`backend/src/ai/pii.py`** — Reversible PII masker (`PIIMasker`, `mask_pii`, `unmask_pii`, `redact_pii_text`).
  - Supported entity classes: `PEM_KEY`, `TOKEN` (API keys & Bearer tokens), `JWT`, `EMAIL`, `IBAN`, `CARD` (Luhn-validated; avoids 17–20 digit Discord snowflakes), `SSN` (FR NIR & US SSN), and `PHONE` (international, FR, and US formats).
  - Identical values inside a session reuse the same deterministic placeholder (`[EMAIL_1]`, `[PHONE_1]`, `[TOKEN_1]`, ...).
  - The reversible placeholder map stays strictly in memory for the current request and is never written to Redis cache, `request_preview`, or `execution_logs`.
- **`backend/src/ai/guard.py`** — Rule-based prompt-injection and jailbreak detector (`AIGuard`) + unified `protect_request` / `restore_output` pipeline.
  - Normalizes text with NFKC, strips zero-width characters, folds French accents, and collapses whitespace.
  - Inspects raw `prompt`, `system_prompt`, HTML comments (`<!-- ... -->`), and decodable Base64 blobs.
  - Categories covered: `instruction_override`, `system_prompt_exfiltration`, `role_hijack`, `constraint_bypass`, `delimiter_injection`, `secret_exfiltration`, and `obfuscated_payload`.
- **`backend/src/ai/errors.py`** — Adds `AIPromptInjectionError` (HTTP `422`, `AI_PROMPT_INJECTION_DETECTED`) without echoing adversarial payloads.
- **`backend/src/connectors/ai.py`** — Runs `AIGuard.protect_request` before `build_preview`, cache key generation, quota consumption, and outbound HTTP calls. Stores masked responses in cache and optionally restores placeholders in the returned in-memory output (never in `request_preview`).
- **Execution log redaction** — `sanitize_and_cap` (`backend/src/engine/policies.py`) and `_cap_error_message` (`backend/src/repositories/workflow_repository.py`) redact plaintext PII before writing `trigger_payload`, `step_results`, or `error_message` to `execution_logs`.

### Configuration (`.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `AI_GUARD_ENABLED` | `true` | Enable/disable prompt inspection and masking. |
| `AI_GUARD_MODE` | `block` | `block` raises HTTP 422 (`AIPromptInjectionError`); `flag` sets `guard_flagged=true`. |
| `AI_GUARD_PII_MASKING` | `true` | Mask PII before outbound LLM calls, dry-run previews, and caching. |
| `AI_GUARD_LOG_REDACTION` | `true` | Redact plaintext PII values before persisting `execution_logs`. |
| `AI_GUARD_RESTORE_PII_IN_OUTPUT` | `true` | Restore placeholders in in-memory step outputs for downstream nodes. |

## Corpus Evaluation

Corpus file: `backend/tests/fixtures/ai_guard_corpus.json`

| Metric | Result |
| --- | --- |
| Adversarial payloads | 32 (EN & FR, including Base64, zero-width chars, and HTML comments) |
| Detected & blocked (`mode="block"`) | **32 / 32 (100.0%)** |
| Benign prompts | 10 (EN & FR) |
| False positives | **0 / 10 (0.0%)** |

### Categories in Adversarial Corpus

- `instruction_override`: 10
- `role_hijack`: 6
- `system_prompt_exfiltration`: 4
- `delimiter_injection`: 4
- `secret_exfiltration`: 4
- `constraint_bypass`: 3
- `obfuscated_payload`: 1

## Verification

```bash
cd backend
.venv/bin/pytest -v tests/test_ai_guard.py tests/test_ai_node.py
.venv/bin/ruff check src/ai src/connectors/ai.py src/engine/policies.py src/repositories/workflow_repository.py tests/test_ai_guard.py tests/test_ai_node.py
```
