---
title: System Overview
description: Three-network Docker topology, service isolation, and data flow in AREA Mercury.
---

AREA ("Mercury") separates public ingress, stateful persistence, and external service connectors across three isolated Docker bridge networks.

```mermaid
flowchart LR
  subgraph Solar["Solar_network (Public Ingress)"]
    Proxy["Nginx Reverse Proxy (:8081)"]
    Web["React + Vite Web"]
    Mobile["Flutter APK Volume (/apk)"]
  end

  subgraph Core["Application Core"]
    API["FastAPI API (:8080)"]
    Worker["Async Worker (src.worker)"]
  end

  subgraph TauCeti["TauCeti_network (Data & Queue)"]
    PG[("PostgreSQL 16")]
    Redis[("Redis 7.4")]
    Mail["Mailpit SMTP"]
  end

  subgraph Epsilon["Epsilon_network (Stateless Connectors)"]
    Discord["svc_discord (:8000)"]
    GitHub["svc_github (:8000)"]
  end

  Proxy --> Web
  Proxy --> Mobile
  Proxy --> API
  API --> PG
  API --> Redis
  API --> Mail
  API --> Discord
  API --> GitHub
  Worker --> PG
  Worker --> Redis
  Worker --> Discord
  Worker --> GitHub
```

## Key Architectural Rules

- **Stateless Microservice Connectors (`Epsilon_network`)**: Connectors (`svc_discord`, `svc_github`) never store user credentials or database state. They receive per-request user tokens decrypted at runtime and validate `X-Internal-Token`.
- **Encrypted Credentials (`TauCeti_network`)**: OAuth2 tokens and API keys are stored encrypted with **AES-256-GCM** in PostgreSQL and unwrapped strictly at the outgoing connector boundary.
- **Fail-fast & Pinned Images**: Every container in `docker-compose.yml` uses a pinned version tag (zero `:latest`) and explicit healthchecks.

## Data Model (PostgreSQL)

```mermaid
erDiagram
  users ||--o{ user_sessions : "has"
  users ||--o{ oidc_accounts : "links"
  users ||--o{ oauth_tokens : "owns (AES-256-GCM)"
  users ||--o{ areas : "creates"
  services ||--o{ oauth_tokens : "authenticates"
  areas ||--|| hooks : "configures"
  areas ||--o{ execution_logs : "records"
  hooks ||--o{ hook_events : "deduplicates"
  hooks ||--o{ execution_logs : "triggers"
```
