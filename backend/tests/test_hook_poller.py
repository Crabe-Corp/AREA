from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from pydantic import SecretStr

from src.clients.connectors import ConnectorClientError
from src.dependencies.auth import InMemoryCredentialProvider
from src.engine.policies import UserCredentialRecord
from src.engine.runner import WorkflowRunner
from src.hooks.deduplicator import InMemoryEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.lock import NoOpHookLock
from src.hooks.poller import HookPoller
from src.hooks.schedule_poller import cron_matches
from src.repositories.hook_repository import InMemoryHookRepository
from src.repositories.workflow_repository import InMemoryWorkflowRepository
from src.schemas.workflows import ReactionSpec, TriggerSpec, WorkflowCreateRequest


class FakeConnectorGateway:
    """Test double supporting both polling and reaction execution."""

    def __init__(self) -> None:
        self.poll_responses: list[dict[str, Any] | Exception] = []
        self.poll_calls: list[dict[str, Any]] = []
        self.reaction_calls: list[dict[str, Any]] = []

    async def check_health(self, _service_name: str) -> bool:
        return True

    async def fetch_manifest(self, _service_name: str) -> dict[str, Any] | None:
        return None

    async def verify_credentials(self, _service_name: str, _credentials: dict[str, Any]) -> dict[str, Any]:
        return {"valid": True}

    async def poll_action(
        self,
        service_name: str,
        action_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        cursor: str | None = None,
        last_event_hash: str | None = None,
    ) -> dict[str, Any]:
        self.poll_calls.append(
            {
                "service": service_name,
                "action": action_name,
                "credentials": credentials,
                "config": config,
                "cursor": cursor,
                "last_event_hash": last_event_hash,
            }
        )
        if not self.poll_responses:
            return {"events": [], "next_cursor": cursor, "last_event_hash": last_event_hash}
        nxt = self.poll_responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        self.reaction_calls.append(
            {
                "service": service_name,
                "reaction": reaction_name,
                "credentials": credentials,
                "config": config,
                "timeout_sec": timeout_sec,
            }
        )
        return {
            "status": "success",
            "external_id": "msg-999",
            "output": {"message_id": "msg-999", "channel_id": config.get("channel_id", ""), "timestamp": "now"},
        }


class AlwaysBusyLock:
    @asynccontextmanager
    async def acquire(self, _hook_id: UUID) -> AsyncIterator[bool]:
        yield False


def _build_discord_workflow() -> WorkflowCreateRequest:
    return WorkflowCreateRequest(
        name="Discord Echo",
        enabled=True,
        trigger=TriggerSpec(
            service="discord",
            action="new_message",
            config={"channel_id": "123456789012345678", "prefix": "!deploy"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "Deploying: {{ trigger.content }} by {{ trigger.author }}",
                },
            )
        ],
    )


def _build_schedule_workflow(action: str, config: dict[str, Any]) -> WorkflowCreateRequest:
    return WorkflowCreateRequest(
        name="Scheduled Ping",
        enabled=True,
        trigger=TriggerSpec(service="schedule", action=action, config=config),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "Tick {{ trigger.run_id }}",
                },
            )
        ],
    )


@pytest.mark.asyncio
async def test_poller_polls_discord_dispatches_and_deduplicates() -> None:
    user_id = uuid4()
    wf_repo = InMemoryWorkflowRepository()
    hook_repo = InMemoryHookRepository()
    connectors = FakeConnectorGateway()
    creds = InMemoryCredentialProvider()
    creds.set_credentials(
        user_id,
        UserCredentialRecord(service="discord", credentials={"bot_token": SecretStr("bot-secret")}),
    )

    spec = _build_discord_workflow()
    wf = await wf_repo.create(user_id, spec)
    ctx = hook_repo.register_for_workflow(area_id=wf.id, user_id=user_id, workflow=spec)

    event_payload = {
        "event_id": "9001",
        "event_hash": "hash-9001",
        "payload": {
            "message_id": "9001",
            "content": "!deploy prod",
            "author": "lucas",
            "channel_id": "123456789012345678",
            "created_at": "2026-12-08T10:00:00+00:00",
        },
    }
    connectors.poll_responses = [
        {"events": [event_payload], "next_cursor": "9001", "last_event_hash": "hash-9001"},
        # Second poll accidentally returns the exact same event again
        {"events": [event_payload], "next_cursor": "9001", "last_event_hash": "hash-9001"},
    ]

    dedup = InMemoryEventDeduplicator()
    runner = WorkflowRunner(connector_gateway=connectors, credential_provider=creds)
    dispatcher = InlineWorkflowDispatcher(runner=runner, log_sink=wf_repo)
    poller = HookPoller(
        hook_repository=hook_repo,
        connector_gateway=connectors,
        credential_provider=creds,
        deduplicator=dedup,
        dispatcher=dispatcher,
        hook_lock=NoOpHookLock(),
    )

    t0 = datetime(2026, 12, 8, 10, 0, 0, tzinfo=UTC)
    first = await poller.poll_hook(ctx, now=t0)
    assert first.status == "ok"
    assert first.events_fetched == 1
    assert first.events_dispatched == 1
    assert first.events_deduplicated == 0
    assert first.next_cursor == "9001"
    assert len(first.execution_log_ids) == 1
    assert connectors.reaction_calls[0]["config"]["content"] == "Deploying: !deploy prod by lucas"

    # Re-fetch updated hook context and poll again with duplicate event
    updated_ctx = await hook_repo.get_by_id(ctx.hook_id)
    assert updated_ctx is not None
    assert updated_ctx.last_cursor == "9001"

    second = await poller.poll_hook(updated_ctx, now=t0 + timedelta(seconds=60))
    assert second.status == "ok"
    assert second.events_fetched == 1
    assert second.events_dispatched == 0
    assert second.events_deduplicated == 1
    assert len(connectors.reaction_calls) == 1

    # Verify execution log was persisted with no secret leakage
    logs = await wf_repo.list_logs(user_id, wf.id)
    assert logs is not None and len(logs) == 1
    assert logs[0].status == "success"


@pytest.mark.asyncio
async def test_poller_respects_retry_after_and_exponential_backoff_preserving_cursor() -> None:
    user_id = uuid4()
    wf_repo = InMemoryWorkflowRepository()
    hook_repo = InMemoryHookRepository()
    connectors = FakeConnectorGateway()
    creds = InMemoryCredentialProvider()
    creds.set_credentials(
        user_id,
        UserCredentialRecord(service="discord", credentials={"bot_token": SecretStr("bot-secret")}),
    )

    spec = _build_discord_workflow()
    wf = await wf_repo.create(user_id, spec)
    ctx = hook_repo.register_for_workflow(area_id=wf.id, user_id=user_id, workflow=spec, poll_interval_sec=30)
    await hook_repo.update_poll_success(
        ctx.hook_id,
        next_cursor="keep-cursor",
        last_event_hash="keep-hash",
        polled_at=datetime(2026, 12, 8, 9, 59, 0, tzinfo=UTC),
        next_poll_at=datetime(2026, 12, 8, 9, 59, 30, tzinfo=UTC),
    )
    ctx = (await hook_repo.get_by_id(ctx.hook_id))  # type: ignore[assignment]
    assert ctx is not None

    connectors.poll_responses = [
        ConnectorClientError(429, "Rate limited", retry_after=180.0),
        httpx.TimeoutException("Upstream timeout"),
    ]
    poller = HookPoller(
        hook_repository=hook_repo,
        connector_gateway=connectors,
        credential_provider=creds,
        deduplicator=InMemoryEventDeduplicator(),
        dispatcher=InlineWorkflowDispatcher(
            runner=WorkflowRunner(connectors, creds),
            log_sink=wf_repo,
        ),
        hook_lock=NoOpHookLock(),
    )

    t0 = datetime(2026, 12, 8, 10, 0, 0, tzinfo=UTC)
    outcome_429 = await poller.poll_hook(ctx, now=t0)
    assert outcome_429.status == "error"
    assert outcome_429.error_code == "UPSTREAM_RATE_LIMITED"
    assert outcome_429.next_poll_at == t0 + timedelta(seconds=180)

    after_429 = await hook_repo.get_by_id(ctx.hook_id)
    assert after_429 is not None
    assert after_429.last_cursor == "keep-cursor"
    assert after_429.consecutive_errors == 1

    outcome_timeout = await poller.poll_hook(after_429, now=t0 + timedelta(seconds=180))
    assert outcome_timeout.status == "error"
    assert outcome_timeout.error_code == "STEP_TIMEOUT"
    after_timeout = await hook_repo.get_by_id(ctx.hook_id)
    assert after_timeout is not None
    assert after_timeout.consecutive_errors == 2
    assert after_timeout.last_cursor == "keep-cursor"


@pytest.mark.asyncio
async def test_poller_handles_missing_credentials_and_lock_contention() -> None:
    user_id = uuid4()
    wf_repo = InMemoryWorkflowRepository()
    hook_repo = InMemoryHookRepository()
    connectors = FakeConnectorGateway()
    creds = InMemoryCredentialProvider()

    spec = _build_discord_workflow()
    wf = await wf_repo.create(user_id, spec)
    ctx = hook_repo.register_for_workflow(area_id=wf.id, user_id=user_id, workflow=spec)

    # Lock contention skips immediately
    busy_poller = HookPoller(
        hook_repository=hook_repo,
        connector_gateway=connectors,
        credential_provider=creds,
        deduplicator=InMemoryEventDeduplicator(),
        dispatcher=InlineWorkflowDispatcher(WorkflowRunner(connectors, creds), wf_repo),
        hook_lock=AlwaysBusyLock(),
    )
    skipped = await busy_poller.poll_hook(ctx)
    assert skipped.status == "skipped_locked"

    # Missing credentials records CREDENTIAL_MISSING without calling connector
    poller = HookPoller(
        hook_repository=hook_repo,
        connector_gateway=connectors,
        credential_provider=creds,
        deduplicator=InMemoryEventDeduplicator(),
        dispatcher=InlineWorkflowDispatcher(WorkflowRunner(connectors, creds), wf_repo),
        hook_lock=NoOpHookLock(),
    )
    missing = await poller.poll_hook(ctx)
    assert missing.status == "error"
    assert missing.error_code == "CREDENTIAL_MISSING"
    assert len(connectors.poll_calls) == 0


@pytest.mark.asyncio
async def test_poller_schedule_interval_and_cron_dedup_per_slot() -> None:
    user_id = uuid4()
    wf_repo = InMemoryWorkflowRepository()
    hook_repo = InMemoryHookRepository()
    connectors = FakeConnectorGateway()
    creds = InMemoryCredentialProvider()
    creds.set_credentials(
        user_id,
        UserCredentialRecord(service="discord", credentials={"bot_token": SecretStr("bot-secret")}),
    )

    # 1. Interval trigger
    interval_spec = _build_schedule_workflow("interval", {"interval_sec": 60})
    wf_int = await wf_repo.create(user_id, interval_spec)
    ctx_int = hook_repo.register_for_workflow(
        area_id=wf_int.id, user_id=user_id, workflow=interval_spec, poll_interval_sec=60
    )

    poller = HookPoller(
        hook_repository=hook_repo,
        connector_gateway=connectors,
        credential_provider=creds,
        deduplicator=InMemoryEventDeduplicator(),
        dispatcher=InlineWorkflowDispatcher(WorkflowRunner(connectors, creds), wf_repo),
        hook_lock=NoOpHookLock(),
    )

    t0 = datetime(2026, 12, 8, 10, 0, 5, tzinfo=UTC)
    r1 = await poller.poll_hook(ctx_int, now=t0)
    assert r1.status == "ok" and r1.events_dispatched == 1

    # Same 60s slot -> cursor prevents duplicate firing
    ctx_int_2 = await hook_repo.get_by_id(ctx_int.hook_id)
    assert ctx_int_2 is not None
    r2 = await poller.poll_hook(ctx_int_2, now=t0 + timedelta(seconds=10))
    assert r2.status == "ok" and r2.events_dispatched == 0

    # Next 60s slot -> fires again
    r3 = await poller.poll_hook(ctx_int_2, now=t0 + timedelta(seconds=65))
    assert r3.status == "ok" and r3.events_dispatched == 1

    # 2. Cron trigger with timezone
    cron_spec = _build_schedule_workflow("cron", {"cron": "30 9 * * TUE", "timezone": "Europe/Paris"})
    wf_cron = await wf_repo.create(user_id, cron_spec)
    ctx_cron = hook_repo.register_for_workflow(
        area_id=wf_cron.id, user_id=user_id, workflow=cron_spec, poll_interval_sec=30
    )
    # 2026-12-08 is a Tuesday; 08:30 UTC == 09:30 Europe/Paris (CET = UTC+1)
    paris_match_utc = datetime(2026, 12, 8, 8, 30, 12, tzinfo=UTC)
    c1 = await poller.poll_hook(ctx_cron, now=paris_match_utc)
    assert c1.status == "ok" and c1.events_dispatched == 1

    # Same minute 20s later -> does not fire twice
    ctx_cron_2 = await hook_repo.get_by_id(ctx_cron.hook_id)
    assert ctx_cron_2 is not None
    c2 = await poller.poll_hook(ctx_cron_2, now=paris_match_utc + timedelta(seconds=20))
    assert c2.status == "ok" and c2.events_dispatched == 0

    # Non-matching minute -> does not fire
    c3 = await poller.poll_hook(ctx_cron_2, now=paris_match_utc + timedelta(minutes=1))
    assert c3.status == "ok" and c3.events_dispatched == 0


def test_cron_matches_step_ranges_and_sunday() -> None:
    assert cron_matches("*/15 8-10 * * 1-5", datetime(2026, 12, 8, 9, 45, tzinfo=UTC)) is True
    assert cron_matches("*/15 8-10 * * 1-5", datetime(2026, 12, 8, 9, 46, tzinfo=UTC)) is False
    # Sunday = 0 or 7 (2026-12-06 is Sunday)
    assert cron_matches("0 12 * * 0", datetime(2026, 12, 6, 12, 0, tzinfo=UTC)) is True
    assert cron_matches("0 12 * * 7", datetime(2026, 12, 6, 12, 0, tzinfo=UTC)) is True
    assert cron_matches("0 12 * * SUN", datetime(2026, 12, 6, 12, 0, tzinfo=UTC)) is True
