import asyncio
import time
from collections import deque
from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import SecretStr

from src.clients.connectors import ConnectorClientError
from src.engine.broker import RedisWorkflowBroker, WorkflowJob
from src.engine.policies import UserCredentialRecord
from src.engine.preflight import WorkflowPreflightService
from src.engine.runner import WorkflowRunner
from src.hooks.dispatcher import RedisQueueWorkflowDispatcher
from src.hooks.schedule_poller import NormalizedTriggerEvent
from src.repositories.workflow_repository import InMemoryWorkflowRepository
from src.schemas.workflows import (
    ReactionSpec,
    TriggerSpec,
    WorkflowCreateRequest,
    WorkflowExecuteRequest,
)
from src.services.workflow_service import WorkflowService
from src.worker import WorkflowWorker
from src.worker_config import WorkerSettings


class _FakeRedisQueue:
    """Minimal async Redis list mock supporting lpush, brpop, and llen."""

    def __init__(self) -> None:
        self._lists: dict[str, deque[bytes]] = {}

    async def lpush(self, key: str, value: str | bytes) -> int:
        bucket = self._lists.setdefault(key, deque())
        raw = value.encode("utf-8") if isinstance(value, str) else value
        bucket.appendleft(raw)
        return len(bucket)

    async def brpop(self, key: str, timeout: int = 0) -> tuple[bytes, bytes] | None:
        bucket = self._lists.get(key)
        if not bucket:
            return None
        return (key.encode("utf-8"), bucket.pop())

    async def llen(self, key: str) -> int:
        return len(self._lists.get(key, ()))


class _SlowOrNormalConnector:
    def __init__(self, *, delay_sec: float = 0.0) -> None:
        self.delay_sec = delay_sec
        self.calls: list[dict[str, Any]] = []

    async def check_health(self, service_name: str) -> bool:
        return True

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        return None

    async def verify_credentials(self, service_name: str, credentials: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "valid": True}

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        if self.delay_sec > 0:
            await asyncio.sleep(self.delay_sec)
        self.calls.append({"service": service_name, "reaction": reaction_name, "config": config})
        return {"message_id": "msg_async_1", "channel_id": config.get("channel_id"), "timestamp": "now"}


class _StaticCredentialProvider:
    async def get_credentials(self, user_id: UUID, service_name: str) -> UserCredentialRecord | None:
        if service_name in ("github", "discord"):
            return UserCredentialRecord(
                service=service_name,
                credentials={"token": SecretStr("secret-tok-1234")},
                scopes=["repo"],
            )
        return None


def _sample_workflow() -> WorkflowCreateRequest:
    return WorkflowCreateRequest(
        name="Async Discord Alert",
        enabled=True,
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="notify",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123", "content": "PR: {{ trigger.title }}"},
                timeout_sec=10.0,
                max_retries=0,
            )
        ],
    )


def test_worker_settings_loaded_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WORKER_QUEUE_KEY", "custom:jobs")
    monkeypatch.setenv("WORKER_STEP_TIMEOUT_SEC", "4.5")
    monkeypatch.setenv("WORKER_RUN_TIMEOUT_SEC", "25.0")
    monkeypatch.setenv("WORKER_MAX_RETRIES", "3")
    monkeypatch.setenv("WORKER_MAX_CONCURRENT_JOBS", "4")

    settings = WorkerSettings()
    assert settings.worker_queue_key == "custom:jobs"
    assert settings.worker_step_timeout_sec == 4.5
    assert settings.worker_run_timeout_sec == 25.0
    assert settings.worker_max_retries == 3
    assert settings.worker_max_concurrent_jobs == 4
    assert settings.to_timeout_policy().step_timeout_sec == 4.5
    assert settings.to_retry_policy().max_retries == 3


@pytest.mark.asyncio
async def test_api_execute_async_enqueues_immediately_and_worker_completes() -> None:
    user_id = uuid4()
    repo = InMemoryWorkflowRepository()
    creds = _StaticCredentialProvider()
    connectors = _SlowOrNormalConnector(delay_sec=0.0)
    redis = _FakeRedisQueue()
    settings = WorkerSettings(worker_async_api_default=True, worker_max_retries=0)
    broker = RedisWorkflowBroker(redis, settings)

    service = WorkflowService(
        repository=repo,
        log_sink=repo,
        preflight=WorkflowPreflightService(connector_gateway=connectors, credential_provider=creds),
        runner=WorkflowRunner(connector_gateway=connectors, credential_provider=creds),
        broker=broker,
        async_default=True,
    )

    created = await repo.create(user_id, _sample_workflow())

    t0 = time.monotonic()
    res = await service.execute_workflow(
        user_id,
        created.id,
        WorkflowExecuteRequest(trigger_payload={"title": "Async PR"}),
    )
    elapsed_ms = (time.monotonic() - t0) * 1000

    assert elapsed_ms < 100
    assert res.status == "pending"
    assert res.log_id == 1
    assert await broker.queue_length() == 1
    assert connectors.calls == []

    worker = WorkflowWorker(
        broker=broker,
        connector_gateway=connectors,
        credential_provider=creds,
        log_sink=repo,
        settings=settings,
    )
    processed = await worker.run_once()
    assert processed is True
    assert await broker.queue_length() == 0
    assert len(connectors.calls) == 1
    assert connectors.calls[0]["config"]["content"] == "PR: Async PR"

    logs = await repo.list_logs(user_id, created.id)
    assert logs is not None and len(logs) == 1
    assert logs[0].id == 1
    assert logs[0].status == "success"
    assert logs[0].steps_count == 1


@pytest.mark.asyncio
async def test_worker_aborts_hanging_reaction_by_timeout_and_logs_failed() -> None:
    user_id = uuid4()
    repo = InMemoryWorkflowRepository()
    creds = _StaticCredentialProvider()
    hanging_connectors = _SlowOrNormalConnector(delay_sec=1.5)
    redis = _FakeRedisQueue()
    settings = WorkerSettings(
        worker_step_timeout_sec=0.15,
        worker_run_timeout_sec=5.0,
        worker_max_retries=0,
    )
    broker = RedisWorkflowBroker(redis, settings)

    created = await repo.create(user_id, _sample_workflow())
    dispatcher = RedisQueueWorkflowDispatcher(broker=broker, log_sink=repo)
    dispatch_res = await dispatcher.dispatch(
        area_id=created.id,
        user_id=user_id,
        hook_id=uuid4(),
        workflow=_sample_workflow(),
        event=NormalizedTriggerEvent(
            event_id="evt-timeout-1",
            event_hash="evt-timeout-1",
            payload={"title": "Slow PR"},
        ),
    )
    assert dispatch_res.status == "pending"
    assert dispatch_res.execution_log_id == 1

    worker = WorkflowWorker(
        broker=broker,
        connector_gateway=hanging_connectors,
        credential_provider=creds,
        log_sink=repo,
        settings=settings,
    )
    assert await worker.run_once() is True

    logs = await repo.list_logs(user_id, created.id)
    assert logs is not None and len(logs) == 1
    assert logs[0].status == "failed"
    assert logs[0].error_code == "STEP_TIMEOUT"
    assert "timed out" in (logs[0].error_message or "").lower()
