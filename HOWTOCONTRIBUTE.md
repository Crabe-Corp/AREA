# How to Contribute a New Service Connector to AREA

AREA uses a pluggable **Service / Trigger / Reaction** architecture (`ENG-EXT`) so you can add new services without modifying the core workflow engine (`WorkflowRunner`, `WorkflowPreflightService`, `validator`) or the `/about.json` route.

There are two ways to add a service:
1. **In-process Python connector** (recommended for internal utilities, webhooks, or rapid prototyping) using `BaseService`, `BaseTrigger`, and `BaseReaction`.
2. **Isolated microservice connector** (`services/<name>/`) exposing `/health`, `/manifest`, `/credentials/verify`, `/actions/{action}/poll`, and `/reactions/{reaction}/execute` over `Epsilon_network`.

---

## 1. Core Contracts (`backend/src/engine/registry.py`)

Every pluggable connector implements:
- **`BaseTrigger`**: declares `name`, `description`, `output_keys`, `required_params`, `trigger_types` (`("poll",)` or `("webhook", "poll")`), `sample_payload`, and optionally `poll(...)`.
- **`BaseReaction`**: declares `name`, `description`, `output_keys`, `required_params`, `sample_output`, and implements `async def execute(*, credentials, config, timeout_sec=None) -> dict[str, Any]`.
- **`BaseService`**: declares `name`, `display_name`, `auth_type` (`"oauth2" | "api_key" | "none"`), `execution_mode` (`"internal" | "microservice"`), `triggers`, and `reactions`.
- **`ServiceRegistry`**: central registry (`get_service_registry()`) that:
  - Auto-discovers modules placed in `backend/src/connectors/`.
  - Keeps `SERVICE_DEFINITIONS` / `SERVICE_CATALOG` synchronized for validation, interpolation (`{{ trigger.* }}`), preflight, and execution.
  - Feeds `/about.json` dynamically via `ConnectorClient.discover_about_services()`.

---

## 2. Step-by-Step: Adding an In-Process Service Connector

### Step 1 — Create a connector module in `backend/src/connectors/`

Create `backend/src/connectors/echo.py`:

```python
from typing import Any

from src.engine.registry import BaseReaction, BaseService, BaseTrigger, ServiceRegistry


class EchoPingTrigger(BaseTrigger):
    name = "ping"
    description = "Triggered when an echo ping payload is received"
    output_keys = frozenset({"message", "timestamp"})
    required_params = frozenset({"channel"})
    trigger_types = ("poll",)
    sample_payload = {"message": "hello", "timestamp": "2026-12-12T12:00:00Z"}

    async def poll(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        cursor: str | None = None,
        last_event_hash: str | None = None,
    ) -> dict[str, Any]:
        return {
            "events": [],
            "cursor": cursor,
        }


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

### Step 2 — Verify auto-discovery & `/about.json`

`get_service_registry()` automatically imports every non-private module in `backend/src/connectors/` and calls `register(registry)` (or registers a top-level `SERVICE` instance).

- `GET /about.json` will immediately list `"echo"` with its `"ping"` action and `"reply"` reaction.
- `POST /api/v1/workflows` and `WorkflowRunner` will immediately validate `{{ trigger.message }}` and execute `echo.reply` with **zero changes** to the engine or routes.

### Step 3 — Run the backend tests

```bash
cd backend
python -m pytest -q
```

---

## 3. Adding a Microservice Connector (`Epsilon_network`)

For external APIs requiring isolated dependencies or OAuth2 flows:
1. Create `services/<name>/` with a FastAPI app exposing:
   - `GET /health`
   - `GET /manifest` (returns `{"name", "actions", "reactions"}`)
   - `POST /credentials/verify`
   - `POST /actions/{action_name}/poll`
   - `POST /reactions/{reaction_name}/execute`
2. Add the service to `docker-compose.yml` on `Epsilon_network` with `INTERNAL_SERVICE_SECRET`.
3. Register its `ServiceDefinition` and `base_url` with `ServiceRegistry.register(defn, base_url="http://svc_<name>:8000")`.
