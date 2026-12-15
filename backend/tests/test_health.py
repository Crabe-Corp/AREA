import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.main import create_app
from src.routes import health as health_routes
from src.worker import WORKER_HEARTBEAT_KEY, WorkflowWorker


class _FakeRedis:
    def __init__(self, *, alive: bool = True) -> None:
        self._store: dict[str, str] = {}
        if alive:
            self._store[WORKER_HEARTBEAT_KEY] = "2026-12-14T00:00:00Z"

    async def exists(self, key: str) -> int:
        return 1 if key in self._store else 0

    async def set(self, key: str, value: str, ex: int | None = None) -> bool:
        self._store[key] = value
        return True

    async def delete(self, key: str) -> int:
        return 1 if self._store.pop(key, None) is not None else 0


class _FakeConnectorClient:
    def __init__(self, statuses: dict[str, bool]) -> None:
        self._statuses = statuses

    async def check_health(self, service_name: str) -> bool:
        return self._statuses.get(service_name, False)


def test_health_all_services_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_db() -> bool:
        return True

    async def fake_redis() -> bool:
        return True

    async def fake_tcp(host: str, port: int, timeout_sec: float) -> str:
        return "ok"

    async def fake_http(url: str, timeout_sec: float) -> str:
        return "ok"

    monkeypatch.setattr(health_routes, "check_db_health", fake_db)
    monkeypatch.setattr(health_routes, "check_redis_health", fake_redis)
    monkeypatch.setattr(health_routes, "get_redis_client", lambda: _FakeRedis(alive=True))
    monkeypatch.setattr(
        health_routes,
        "get_connector_client",
        lambda: _FakeConnectorClient({"discord": True, "github": True, "jenkins": True}),
    )
    monkeypatch.setattr(health_routes, "_check_tcp", fake_tcp)
    monkeypatch.setattr(health_routes, "_check_http", fake_http)
    monkeypatch.setattr(
        health_routes,
        "get_health_settings",
        lambda: health_routes.HealthSettings(smtp_host="mailpit", smtp_port=1025),
    )

    app = create_app(enable_scheduler=False)

    with TestClient(app) as client:
        app.state.hook_scheduler = SimpleNamespace(
            snapshot=lambda: SimpleNamespace(enabled=True, running=True),
        )
        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["checks"] == {
            "api": "ok",
            "database": "ok",
            "redis": "ok",
            "hooks_scheduler": "ok",
            "worker": "ok",
            "svc_discord": "ok",
            "svc_github": "ok",
            "svc_jenkins": "ok",
            "mailpit": "ok",
            "client_web": "ok",
            "reverse_proxy": "ok",
        }


def test_health_degraded_when_db_or_redis_down(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_db() -> bool:
        return False

    async def fake_redis() -> bool:
        return False

    async def fake_tcp(host: str, port: int, timeout_sec: float) -> str:
        return "ok"

    async def fake_http(url: str, timeout_sec: float) -> str:
        return "error"

    monkeypatch.setattr(health_routes, "check_db_health", fake_db)
    monkeypatch.setattr(health_routes, "check_redis_health", fake_redis)
    monkeypatch.setattr(
        health_routes,
        "get_connector_client",
        lambda: _FakeConnectorClient({"discord": True, "github": False}),
    )
    monkeypatch.setattr(health_routes, "_check_tcp", fake_tcp)
    monkeypatch.setattr(health_routes, "_check_http", fake_http)
    monkeypatch.setattr(
        health_routes,
        "get_health_settings",
        lambda: health_routes.HealthSettings(smtp_host=None),
    )

    app = create_app(enable_scheduler=False)
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "degraded"
        assert body["checks"]["database"] == "error"
        assert body["checks"]["redis"] == "error"
        assert body["checks"]["worker"] == "unknown"
        assert body["checks"]["svc_discord"] == "ok"
        assert body["checks"]["svc_github"] == "error"
        assert body["checks"]["mailpit"] == "disabled"
        assert body["checks"]["client_web"] == "error"


def test_worker_heartbeat_lifecycle() -> None:
    fake_redis = _FakeRedis(alive=False)
    fake_broker = SimpleNamespace(_redis=fake_redis)
    worker = WorkflowWorker(
        broker=fake_broker,  # type: ignore[arg-type]
        connector_gateway=SimpleNamespace(),  # type: ignore[arg-type]
        credential_provider=SimpleNamespace(),  # type: ignore[arg-type]
    )

    async def _run() -> None:
        assert await fake_redis.exists(WORKER_HEARTBEAT_KEY) == 0
        await worker._refresh_heartbeat()
        assert await fake_redis.exists(WORKER_HEARTBEAT_KEY) == 1
        await worker._clear_heartbeat()
        assert await fake_redis.exists(WORKER_HEARTBEAT_KEY) == 0

    asyncio.run(_run())
