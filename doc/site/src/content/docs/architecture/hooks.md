---
title: Hooks & Webhooks
description: Autonomous polling scheduler, Redis distributed locks, hybrid deduplication, and HMAC-verified webhooks.
---

## Autonomous Polling (`HookScheduler`)

```mermaid
sequenceDiagram
  participant Sched as HookScheduler (Tick)
  participant Lock as RedisLock
  participant Conn as Connector / SchedulePoller
  participant Dedup as HybridEventDeduplicator
  participant Disp as RedisQueueWorkflowDispatcher
  participant Queue as Redis Job Queue

  Sched->>Lock: Acquire per-hook lock
  alt Lock acquired
    Sched->>Conn: Poll action (cursor, last_event_hash)
    Conn-->>Sched: New events + next_cursor
    loop Each event
      Sched->>Dedup: Claim (hook_id, event_hash)
      alt First time seen
        Dedup-->>Sched: Claimed (Redis SET NX + DB)
        Sched->>Disp: Dispatch WorkflowJob
        Disp->>Queue: LPUSH job + INSERT pending log
      else Duplicate
        Dedup-->>Sched: Skip
      end
    end
    Sched->>Lock: Release lock
  end
```

`HookScheduler` runs on a configurable tick (`HOOKS_TICK_INTERVAL_SEC`, default `5.0s`):

1. Queries due hooks from PostgreSQL.
2. Acquires a per-hook distributed lock in Redis (`hooks/lock.py`) so multiple API replicas never poll the same hook simultaneously.
3. Calls the connector's `/actions/{action}/poll` (or internal `SchedulePoller` for `cron` / `interval` triggers).
4. Deduplicates events via `HybridEventDeduplicator` (fast Redis `SET NX` + PostgreSQL unique constraint fallback).
5. Dispatches each new event through `RedisQueueWorkflowDispatcher` onto the async worker queue.

## Inbound Webhooks

```mermaid
flowchart LR
  Ext["GitHub Webhook"] --> Route["POST /api/v1/webhooks/github/{hook_id}"]
  Route --> Cipher["WebhookSecretCipher (Decrypt AES-256-GCM)"]
  Cipher --> HMAC["Verify X-Hub-Signature-256 (HMAC-SHA256)"]
  HMAC --> Dedup["HybridEventDeduplicator"]
  Dedup --> Queue["RedisQueueWorkflowDispatcher -> Worker"]
```

- Webhook secrets are encrypted at rest with **AES-256-GCM** (`WebhookSecretCipher`).
- GitHub deliveries are verified with constant-time **HMAC-SHA256** (`X-Hub-Signature-256`) before deduplication and dispatch.
