---
title: Add a Service Connector
description: Extend AREA with new Triggers and REActions using BaseService, BaseTrigger, BaseReaction, and ServiceRegistry.
---

AREA uses a pluggable **Service / Trigger / Reaction** registry (`backend/src/engine/registry.py`) so adding a new service requires **zero changes** to `WorkflowRunner`, `WorkflowPreflightService`, or `/about.json`.

```mermaid
flowchart TD
  Plugins["src/connectors/*.py (BaseService, BaseTrigger, BaseReaction)"] --> Reg["ServiceRegistry (get_service_registry)"]
  Micro["Epsilon_network Microservices (svc_discord, svc_github)"] --> Reg
  Reg --> Catalog["SERVICE_DEFINITIONS & SERVICE_CATALOG"]
  Reg --> Client["ConnectorClient"]
  Client --> About["GET /about.json"]
  Client --> Runner["WorkflowRunner & HookScheduler"]
  Catalog --> Preflight["WorkflowPreflightService & Validator"]
```

## Option A — In-Process Python Connector

Create a module in `backend/src/connectors/<name>.py`:

```python title="backend/src/connectors/echo.py"
from typing import Any
from src.engine.registry import BaseReaction, BaseService, BaseTrigger, ServiceRegistry

class EchoPingTrigger(BaseTrigger):
    name = "ping"
    description = "Triggered when an echo ping payload is received"
    output_keys = frozenset({"message", "timestamp"})
    required_params = frozenset({"channel"})
    trigger_types = ("poll",)
    sample_payload = {"message": "hello", "timestamp": "2026-12-12T12:00:00Z"}

class EchoReplyReaction(BaseReaction):
    name = "reply"
    description = "Echo back a formatted message"
    output_keys = frozenset({"echoed"})
    required_params = frozenset({"text"})
    sample_output = {"echoed": "hello"}

    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        return {"echoed": str(config["text"])}

class EchoService(BaseService):
    name = "echo"
    display_name = "Echo"
    auth_type = "none"
    execution_mode = "internal"
    triggers = (EchoPingTrigger(),)
    reactions = (EchoReplyReaction(),)

def register(registry: ServiceRegistry) -> None:
    registry.register(EchoService())
```

`get_service_registry()` auto-discovers every non-private module in `backend/src/connectors/` and immediately:
- Exposes it in `GET /about.json`.
- Enables `{{ trigger.* }}` validation and preflight checks.
- Routes `ConnectorClient.execute_reaction()` and `poll_action()` to your plugin.

## Option B — Isolated Microservice (`Epsilon_network`)

1. Create `services/<name>/` exposing `/health`, `/manifest`, `/credentials/verify`, `/actions/{action}/poll`, and `/reactions/{reaction}/execute`.
2. Add it to `docker-compose.yml` on `Epsilon_network` with `INTERNAL_SERVICE_SECRET`.
3. Register its `ServiceDefinition` and `base_url` via `ServiceRegistry.register(defn, base_url="http://svc_<name>:8000")`.
