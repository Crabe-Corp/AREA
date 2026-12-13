---
title: Security & Threat Model
description: Credential encryption, SSRF/interpolation hardening, anti-IDOR ownership, and container isolation.
---

## Security Controls Implemented

```mermaid
flowchart LR
  Client["Web / Mobile Client"] -- "JWT / OIDC SSO" --> API["FastAPI API (Anti-IDOR user_id scope)"]
  API -- "AES-256-GCM" --> PG[("PostgreSQL (oauth_tokens, hooks)")]
  Worker["Async Worker"] -- "Decrypt at boundary" --> Boundary["ConnectorClient (+ X-Internal-Token)"]
  Boundary -- "HTTPS / Epsilon_network" --> Svc["svc_discord / svc_github"]
```

- **Credential Encryption**: OAuth2 tokens and webhook secrets are encrypted at rest with **AES-256-GCM** (`src/hooks/crypto.py`).
- **Zero-Eval Interpolation**: Workflow template resolution (`{{ trigger.* }}`) uses strict key-path lookup (`src/engine/interpolator.py`) — never `eval()`.
- **Anti-IDOR**: Every workflow, log, and hook query is scoped by `user_id == current_user_id`, returning `404` on unauthorized access.
- **Secret Scrubbing**: Raw tokens are stripped (`***`) before any execution log or error message is persisted.
- **Internal Service Auth**: Microservice connectors on `Epsilon_network` enforce `X-Internal-Token` validation.
- **Fail-Fast Environment**: `docker-compose.yml` rejects missing secrets at startup.
