---
title: Workflow Engine & Async Worker
description: How AREA validates, interpolates, queues, and executes multi-node workflows with timeouts and retries.
---

## Execution Pipeline

```mermaid
sequenceDiagram
  participant Client as Web / Mobile / Hook
  participant API as FastAPI API
  participant DB as PostgreSQL (execution_logs)
  participant Redis as Redis Queue (LPUSH/BRPOP)
  participant Worker as WorkflowWorker
  participant Conn as Connector (svc_* / Plugin)

  Client->>API: POST /api/v1/workflows/{id}/execute
  API->>DB: INSERT execution_log (status = pending)
  API->>Redis: LPUSH WorkflowJob (log_id)
  API-->>Client: 200 OK { status: "pending", log_id } (<100ms)

  Worker->>Redis: BRPOP WorkflowJob
  Worker->>Conn: Execute REAction(s) (step_timeout, retries)
  alt Success
    Conn-->>Worker: Output JSON
    Worker->>DB: UPDATE execution_log (status = success, step_results)
  else Timeout / Error
    Worker->>DB: UPDATE execution_log (status = failed, error_code = STEP_TIMEOUT)
  end
```

## 6-Layer Preflight & Node Graph

```mermaid
flowchart TD
  Start["Trigger Event / Manual Run"] --> Pre["6-Layer Preflight (Structure, Catalog, Interpolation, Health, Credentials)"]
  Pre --> Interp["Safe Interpolator ({{ trigger.* }}, zero eval)"]
  Interp --> Cond{"ConditionSpec (IF / ELSE)?"}
  Cond -- "True" --> Then["then_reactions"]
  Cond -- "False" --> Else["else_reactions"]
  Cond -- "None" --> Linear["reactions"]
  Then --> Exec["Execute Step (TimeoutPolicy + RetryPolicy)"]
  Else --> Exec
  Linear --> Exec
  Exec --> Scrub["Scrub Secrets (***) & Cap 32KB"]
  Scrub --> Log[("Persist execution_logs")]
```

## Safe Interpolation & Conditions (`MVP-10`)

- Templates use `{{ trigger.<key> }}` or `{{ <step_id>.<key> }}` resolved by `src/engine/interpolator.py` — **zero `eval()` / `exec()`**.
- Non-nested `IF / ELSE` branching (`ConditionSpec`) supports operators `eq`, `neq`, `contains`, `not_contains`, `gt`, `lt`, `exists`, `is_empty`.
- Pre-execution 6-layer preflight (`WorkflowPreflightService`) verifies structure, catalog keys, placeholder references, connector health, and user credentials.

## Timeouts, Retries & Secret Scrubbing

- **Double Timeout Budget**: each reaction respects `min(node.timeout_sec, WORKER_STEP_TIMEOUT_SEC)` and the entire run is bounded by `WORKER_RUN_TIMEOUT_SEC`.
- **Transient Retries**: HTTP `429`, `502`, `503`, `504` and network errors retry with bounded exponential backoff (`RetryPolicy`).
- **Secret Scrubbing**: raw tokens/secrets are scrubbed (`***`) from `step_results` and `error_message` before persistence in `execution_logs`.
