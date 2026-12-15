from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, Protocol
from uuid import UUID

import httpx

from src.clients.connectors import ConnectorClientError
from src.engine.catalog import get_service_definition
from src.engine.policies import ICredentialProvider, map_http_status_to_error_code
from src.hooks.deduplicator import EventSource, IEventDeduplicator
from src.hooks.dispatcher import IWorkflowTriggerDispatcher
from src.hooks.lock import IHookLock
from src.hooks.schedule_poller import NormalizedTriggerEvent, evaluate_schedule_action
from src.logger.logger import logger as AppLogger
from src.repositories.hook_repository import HookContext, IHookRepository

log = AppLogger("hooks.poller")

PollOutcomeStatus = Literal["ok", "skipped_locked", "skipped_inactive", "error"]


class IConnectorPollGateway(Protocol):
    """Minimal connector gateway interface required by HookPoller."""

    async def poll_action(
        self,
        service_name: str,
        action_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        cursor: str | None = None,
        last_event_hash: str | None = None,
    ) -> dict[str, Any]:
        """Poll a connector microservice action."""
        ...


@dataclass(frozen=True)
class PollOutcome:
    """Structured summary returned after polling a single hook."""

    hook_id: UUID
    status: PollOutcomeStatus
    events_fetched: int = 0
    events_dispatched: int = 0
    events_deduplicated: int = 0
    next_cursor: str | None = None
    execution_log_ids: list[int] = field(default_factory=list)
    error_code: str | None = None
    next_poll_at: datetime | None = None


def compute_error_backoff_sec(
    *,
    poll_interval_sec: int,
    consecutive_errors: int,
    max_backoff_sec: int = 3_600,
    retry_after_sec: float | None = None,
) -> float:
    """Compute bounded exponential backoff respecting upstream Retry-After hints."""
    exponent = min(max(0, consecutive_errors), 6)
    exponential = float(poll_interval_sec * (2**exponent))
    base = max(exponential, retry_after_sec or 0.0)
    return min(base, float(max_backoff_sec))


def _parse_connector_events(raw_events: Any) -> list[NormalizedTriggerEvent]:
    if not isinstance(raw_events, list):
        return []
    parsed: list[NormalizedTriggerEvent] = []
    for item in raw_events:
        if not isinstance(item, dict):
            continue
        event_id = str(item.get("event_id") or "")
        event_hash = str(item.get("event_hash") or "")
        payload = item.get("payload")
        if event_id and event_hash and isinstance(payload, dict):
            parsed.append(
                NormalizedTriggerEvent(
                    event_id=event_id,
                    event_hash=event_hash,
                    payload=payload,
                )
            )
    return parsed


class HookPoller:
    """Executes one polling cycle for a Hook with locking, deduplication, dispatch, and backoff."""

    def __init__(
        self,
        hook_repository: IHookRepository,
        connector_gateway: IConnectorPollGateway,
        credential_provider: ICredentialProvider,
        deduplicator: IEventDeduplicator,
        dispatcher: IWorkflowTriggerDispatcher,
        hook_lock: IHookLock,
        *,
        max_backoff_sec: int = 3_600,
    ) -> None:
        self._hooks = hook_repository
        self._connectors = connector_gateway
        self._credentials = credential_provider
        self._deduplicator = deduplicator
        self._dispatcher = dispatcher
        self._lock = hook_lock
        self._max_backoff_sec = max_backoff_sec

    async def poll_hook(
        self,
        ctx: HookContext,
        *,
        now: datetime | None = None,
        force: bool = False,
    ) -> PollOutcome:
        """Poll `ctx`, deduplicate emitted events, dispatch workflows, and persist cursor/backoff."""
        poll_time = (now or datetime.now(UTC)).astimezone(UTC)
        if not force and not ctx.is_active:
            return PollOutcome(hook_id=ctx.hook_id, status="skipped_inactive")

        async with self._lock.acquire(ctx.hook_id) as acquired:
            if not acquired:
                return PollOutcome(hook_id=ctx.hook_id, status="skipped_locked")
            return await self._poll_locked(ctx, poll_time=poll_time)

    async def _poll_locked(self, ctx: HookContext, *, poll_time: datetime) -> PollOutcome:
        trigger = ctx.workflow.trigger
        svc_def = get_service_definition(ctx.service_name)
        source: EventSource = "schedule" if ctx.service_name == "schedule" else "poll"

        try:
            events, next_cursor, last_event_hash = await self._fetch_events(
                ctx=ctx,
                requires_auth=svc_def.requires_auth if svc_def is not None else True,
                poll_time=poll_time,
            )
        except _HookPollFailure as failure:
            backoff_sec = compute_error_backoff_sec(
                poll_interval_sec=ctx.poll_interval_sec,
                consecutive_errors=ctx.consecutive_errors + 1,
                max_backoff_sec=self._max_backoff_sec,
                retry_after_sec=failure.retry_after_sec,
            )
            next_poll_at = poll_time + timedelta(seconds=backoff_sec)
            await self._hooks.update_poll_failure(
                ctx.hook_id,
                error_code=failure.error_code,
                polled_at=poll_time,
                next_poll_at=next_poll_at,
            )
            log.log(
                f"Poll failed for hook={ctx.hook_id} service={ctx.service_name} "
                f"code={failure.error_code} backoff_sec={int(backoff_sec)}",
                "WARNING",
            )
            return PollOutcome(
                hook_id=ctx.hook_id,
                status="error",
                error_code=failure.error_code,
                next_poll_at=next_poll_at,
            )

        dispatched = 0
        deduplicated = 0
        execution_log_ids: list[int] = []
        latest_hash = last_event_hash

        for event in events:
            claim = await self._deduplicator.try_claim(
                hook_id=ctx.hook_id,
                event_hash=event.event_hash,
                event_id=event.event_id,
                source=source,
            )
            if not claim.claimed:
                deduplicated += 1
                continue

            result = await self._dispatcher.dispatch(
                area_id=ctx.area_id,
                user_id=ctx.user_id,
                hook_id=ctx.hook_id,
                workflow=ctx.workflow,
                event=event,
            )
            dispatched += 1
            latest_hash = event.event_hash
            if result.execution_log_id is not None:
                execution_log_ids.append(result.execution_log_id)
                await self._deduplicator.attach_execution_log(
                    claim.hook_event_id,
                    result.execution_log_id,
                )

        next_poll_at = poll_time + timedelta(seconds=ctx.poll_interval_sec)
        await self._hooks.update_poll_success(
            ctx.hook_id,
            next_cursor=next_cursor,
            last_event_hash=latest_hash,
            polled_at=poll_time,
            next_poll_at=next_poll_at,
        )
        if dispatched > 0:
            log.log(
                f"Hook {ctx.hook_id} ({trigger.service}.{trigger.action}) dispatched={dispatched} "
                f"deduplicated={deduplicated}",
                "INFO",
            )
        return PollOutcome(
            hook_id=ctx.hook_id,
            status="ok",
            events_fetched=len(events),
            events_dispatched=dispatched,
            events_deduplicated=deduplicated,
            next_cursor=next_cursor if next_cursor is not None else ctx.last_cursor,
            execution_log_ids=execution_log_ids,
            next_poll_at=next_poll_at,
        )

    async def _fetch_events(
        self,
        *,
        ctx: HookContext,
        requires_auth: bool,
        poll_time: datetime,
    ) -> tuple[list[NormalizedTriggerEvent], str | None, str | None]:
        trigger = ctx.workflow.trigger
        if ctx.service_name in {"manual", "webhook", "subworkflow"}:
            return ([], ctx.last_cursor, ctx.last_event_hash)

        if ctx.service_name == "schedule":
            try:
                schedule_result = evaluate_schedule_action(
                    hook_id=ctx.hook_id,
                    action_name=trigger.action,
                    config=trigger.config,
                    cursor=ctx.last_cursor,
                    now=poll_time,
                )
            except ValueError as exc:
                raise _HookPollFailure("INVALID_PARAM_FORMAT") from exc
            return (
                schedule_result.events,
                schedule_result.next_cursor,
                schedule_result.last_event_hash,
            )

        plain_credentials: dict[str, Any] = {}
        if requires_auth:
            if trigger.credential_id is not None:
                record = await self._credentials.get_credentials(
                    ctx.user_id, ctx.service_name, credential_id=trigger.credential_id
                )
            else:
                record = await self._credentials.get_credentials(ctx.user_id, ctx.service_name)
            if record is None:
                raise _HookPollFailure("CREDENTIAL_MISSING")
            if record.revoked_at is not None:
                raise _HookPollFailure("CREDENTIAL_REVOKED")
            if record.expires_at is not None and record.expires_at <= poll_time:
                raise _HookPollFailure("CREDENTIAL_EXPIRED")
            plain_credentials = record.to_plain_dict()

        try:
            response = await self._connectors.poll_action(
                service_name=ctx.service_name,
                action_name=trigger.action,
                credentials=plain_credentials,
                config=trigger.config,
                cursor=ctx.last_cursor,
                last_event_hash=ctx.last_event_hash,
            )
        except ConnectorClientError as exc:
            error_code = map_http_status_to_error_code(exc.status_code)
            raise _HookPollFailure(error_code, retry_after_sec=exc.retry_after) from exc
        except httpx.TimeoutException as exc:
            raise _HookPollFailure("STEP_TIMEOUT") from exc
        except httpx.HTTPError as exc:
            raise _HookPollFailure("SERVICE_UNAVAILABLE") from exc

        events = _parse_connector_events(response.get("events"))
        next_cursor = response.get("next_cursor")
        last_event_hash = response.get("last_event_hash")
        return (
            events,
            str(next_cursor) if next_cursor is not None else None,
            str(last_event_hash) if last_event_hash is not None else None,
        )


class _HookPollFailure(Exception):
    def __init__(self, error_code: str, *, retry_after_sec: float | None = None) -> None:
        self.error_code = error_code
        self.retry_after_sec = retry_after_sec
        super().__init__(error_code)
