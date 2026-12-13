---
title: API & /about.json Reference
description: Core REST endpoints, OpenAPI v3 contract, and AREA Service Discovery format.
---

The FastAPI server exposes interactive documentation at `/docs` (Swagger UI) and `/redoc`, plus the raw schema at `/openapi.json`.

## Service Discovery (`GET /about.json`)

Returns the client IP, server Unix timestamp, and all active services with their triggers (`actions`) and `reactions`:

```json
{
  "client": { "host": "127.0.0.1" },
  "server": {
    "current_time": 1797082063,
    "services": [
      {
        "name": "discord",
        "actions": [{ "name": "new_message", "description": "..." }],
        "reactions": [{ "name": "send_message", "description": "..." }]
      },
      {
        "name": "github",
        "actions": [{ "name": "pull_request_opened", "description": "..." }],
        "reactions": [{ "name": "create_issue", "description": "..." }]
      }
    ]
  }
}
```

## Key Endpoint Groups

| Prefix | Purpose |
|---|---|
| `/health` | Liveness and readiness checks |
| `/about.json` | Dynamic AREA Service Discovery |
| `/api/v1/auth/*` | Registration, email confirmation, JWT login, OIDC SSO |
| `/api/v1/services/*` | OAuth2 & API key connections per user |
| `/api/v1/workflows/*` | CRUD, `preflight`, `dry-run`, `execute`, `toggle`, paginated `logs`, and workflow hook controls (`/{id}/hook`, `rotate-secret`, `poll-now`) |
| `/api/v1/webhooks/github/{hook_id}` | Inbound HMAC-SHA256 verified GitHub webhooks |
