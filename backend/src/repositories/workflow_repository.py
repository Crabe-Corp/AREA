import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from sqlalchemy import desc, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.config import get_ai_settings
from src.ai.pii import redact_pii_text
from src.db.models.auth import User
from src.db.models.logs import ExecutionLog
from src.db.models.services import Service
from src.db.models.workflows import Area, Hook
from src.engine.catalog import get_service_definition
from src.engine.policies import (
    MAX_LOG_PAYLOAD_BYTES,
    MAX_LOG_STRING_LEN,
    map_db_status_to_api,
    map_run_status_to_db,
    sanitize_and_cap,
)
from src.schemas.workflows import (
    ConditionSpec,
    ErrorCode,
    ExecutionLogResponse,
    ReactionSpec,
    RunStatus,
    TriggerSpec,
    WorkflowCreateRequest,
    WorkflowResponse,
)


class IWorkflowRepository(Protocol):
    """Repository abstraction for AREA workflows and execution log queries."""

    async def list_by_user(self, user_id: UUID) -> list[WorkflowResponse]:
        """Return all workflows belonging to `user_id`."""
        ...

    async def get_by_id(self, user_id: UUID, area_id: UUID) -> WorkflowResponse | None:
        """Return one workflow strictly owned by `user_id`, or None."""
        ...

    async def create(self, user_id: UUID, workflow: WorkflowCreateRequest) -> WorkflowResponse:
        """Persist a new workflow and synchronize its trigger hook."""
        ...

    async def update(
        self,
        user_id: UUID,
        area_id: UUID,
        workflow: WorkflowCreateRequest,
    ) -> WorkflowResponse | None:
        """Update an owned workflow and synchronize its trigger hook, or return None."""
        ...

    async def delete(self, user_id: UUID, area_id: UUID) -> bool:
        """Delete an owned workflow. Returns True if deleted, False if not found/owned."""
        ...

    async def set_enabled(
        self,
        user_id: UUID,
        area_id: UUID,
        enabled: bool,
    ) -> WorkflowResponse | None:
        """Enable or disable an owned workflow and its trigger hooks."""
        ...

    async def list_logs(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        limit: int = 20,
        before_id: int | None = None,
    ) -> list[ExecutionLogResponse] | None:
        """Return paginated execution logs for an owned workflow, or None if not owned."""
        ...


def _clamp_limit(limit: int) -> int:
    return max(1, min(limit, 100))


def _resolve_hook_params(trigger: TriggerSpec) -> tuple[str, int]:
    svc_def = get_service_definition(trigger.service)
    action_def = svc_def.actions.get(trigger.action) if svc_def is not None else None
    supported = action_def.trigger_types if action_def and action_def.trigger_types else ("poll",)

    if trigger.trigger_type is not None and trigger.trigger_type in supported:
        trigger_type = trigger.trigger_type
    elif "poll" in supported:
        trigger_type = "poll"
    else:
        trigger_type = supported[0]

    if trigger.poll_interval_sec is not None:
        poll_interval_sec = max(10, min(trigger.poll_interval_sec, 86_400))
    elif trigger.service == "schedule" and trigger.action == "interval":
        raw_interval = trigger.config.get("interval_sec", 60)
        try:
            poll_interval_sec = max(10, min(int(raw_interval), 86_400))
        except (TypeError, ValueError):
            poll_interval_sec = 60
    elif trigger.service == "schedule" and trigger.action == "cron":
        poll_interval_sec = 30
    else:
        poll_interval_sec = 60
    return trigger_type, poll_interval_sec


def _cap_json_bytes(value: Any, max_bytes: int = MAX_LOG_PAYLOAD_BYTES) -> Any:
    sanitized = sanitize_and_cap(value)
    encoded = json.dumps(sanitized, default=str).encode("utf-8")
    if len(encoded) <= max_bytes:
        return sanitized
    compact = sanitize_and_cap(value, max_str_len=256)
    encoded_compact = json.dumps(compact, default=str).encode("utf-8")
    if len(encoded_compact) <= max_bytes:
        return compact
    if isinstance(compact, list):
        return compact[:20]
    return {"_truncated": True, "_reason": "payload_exceeded_byte_limit"}


def _prepare_step_results_for_storage(
    step_results: list[dict[str, Any]],
    *,
    status: RunStatus,
    error_code: ErrorCode | None,
    idempotency_key: str | None,
) -> list[dict[str, Any]]:
    sanitized_steps = _cap_json_bytes(step_results)
    stored: list[dict[str, Any]] = sanitized_steps if isinstance(sanitized_steps, list) else []
    if status in ("skipped", "deferred") or error_code is not None or idempotency_key is not None:
        stored = [
            *stored,
            {
                "node_type": "run_meta",
                "outcome": status,
                "error_code": error_code,
                "idempotency_key": idempotency_key,
            },
        ]
    return stored


def _extract_error_code(step_results: list[dict[str, Any]] | None) -> ErrorCode | None:
    if not step_results:
        return None
    for entry in step_results:
        if isinstance(entry, dict) and entry.get("node_type") == "run_meta":
            code = entry.get("error_code")
            if isinstance(code, str):
                return code  # type: ignore[return-value]
    return None


def _strip_run_meta(step_results: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if not step_results:
        return []
    return [entry for entry in step_results if not (isinstance(entry, dict) and entry.get("node_type") == "run_meta")]


def _cap_error_message(error_message: str | None) -> str | None:
    if error_message is None:
        return None
    cleaned = redact_pii_text(error_message) if get_ai_settings().ai_guard_log_redaction else error_message
    if len(cleaned) > MAX_LOG_STRING_LEN:
        return cleaned[:MAX_LOG_STRING_LEN] + "...[truncated]"
    return cleaned


def _serialize_triggers_to_jsonb(primary: TriggerSpec, extra_triggers: list[TriggerSpec]) -> dict[str, Any]:
    data = primary.model_dump(mode="json")
    if extra_triggers:
        data["_extra_triggers"] = [t.model_dump(mode="json") for t in extra_triggers]
    return data


def _deserialize_triggers_from_jsonb(raw: dict[str, Any]) -> tuple[TriggerSpec, list[TriggerSpec]]:
    cleaned = dict(raw) if isinstance(raw, dict) else {}
    raw_extra = cleaned.pop("_extra_triggers", None)
    primary = TriggerSpec.model_validate(cleaned)
    extras = (
        [TriggerSpec.model_validate(item) for item in raw_extra if isinstance(item, dict)]
        if isinstance(raw_extra, list)
        else []
    )
    return primary, extras


def _pick_hook_trigger(primary: TriggerSpec, extra_triggers: list[TriggerSpec]) -> TriggerSpec:
    """Select the autonomous hook trigger (preferring non-manual when combined with Manual Trigger)."""
    for candidate in (primary, *extra_triggers):
        if candidate.service != "manual":
            return candidate
    return primary


def _area_to_response(area: Area) -> WorkflowResponse:
    primary_trigger, extra_triggers = _deserialize_triggers_from_jsonb(area.trigger)
    return WorkflowResponse(
        id=area.id,
        user_id=area.user_id,
        name=area.name,
        description=area.description or "",
        enabled=area.enabled,
        trigger=primary_trigger,
        extra_triggers=extra_triggers,
        condition=ConditionSpec.model_validate(area.condition) if area.condition is not None else None,
        reactions=[ReactionSpec.model_validate(item) for item in area.reactions],
        created_at=area.created_at,
        updated_at=area.updated_at,
    )


def _log_to_response(row: ExecutionLog) -> ExecutionLogResponse:
    raw_steps = row.step_results if isinstance(row.step_results, list) else []
    api_status = map_db_status_to_api(row.status, raw_steps)
    return ExecutionLogResponse(
        id=int(row.id),
        area_id=row.area_id,
        status=api_status,
        steps_count=row.steps_count,
        trigger_payload=row.trigger_payload if isinstance(row.trigger_payload, dict) else {},
        step_results=_strip_run_meta(raw_steps),
        error_code=_extract_error_code(raw_steps),
        error_message=row.error_message,
        duration_ms=row.duration_ms,
        executed_at=row.executed_at,
    )


class PostgresWorkflowRepository:
    """Async SQLAlchemy implementation of IWorkflowRepository and IExecutionLogSink."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def ensure_service(self, service_name: str) -> UUID:
        """Idempotently resolve or create a `services` row for any catalog service."""
        existing = await self._session.scalar(select(Service.id).where(Service.name == service_name))
        if existing is not None:
            return existing

        svc_def = get_service_definition(service_name)
        display_name = svc_def.display_name if svc_def is not None else service_name.title()
        auth_type = svc_def.auth_type if svc_def is not None else "api_key"
        stmt = (
            pg_insert(Service)
            .values(
                name=service_name,
                display_name=display_name,
                auth_type=auth_type,
                is_enabled=True,
                service_metadata={},
            )
            .on_conflict_do_nothing(index_elements=[Service.name])
        )
        await self._session.execute(stmt)
        service_id = await self._session.scalar(select(Service.id).where(Service.name == service_name))
        if service_id is None:
            raise RuntimeError(f"Failed to resolve service '{service_name}' after upsert.")
        return service_id

    async def ensure_user(self, user_id: UUID) -> None:
        """Idempotently ensure `user_id` exists in `users` until MVP-07 JWT auth is wired."""
        stmt = (
            pg_insert(User)
            .values(
                id=user_id,
                name="AREA User",
                email=f"user-{user_id}@local.area",
                role="user",
                locale="fr",
                is_verified=True,
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["id"])
        )
        await self._session.execute(stmt)

    async def _sync_hook(self, area: Area, trigger: TriggerSpec, *, reset_cursor: bool = False) -> None:
        existing_hooks = list(await self._session.scalars(select(Hook).where(Hook.area_id == area.id)))
        service_id = await self.ensure_service(trigger.service)
        trigger_type, poll_interval_sec = _resolve_hook_params(trigger)

        if existing_hooks:
            primary = existing_hooks[0]
            if reset_cursor or primary.service_id != service_id or primary.trigger_type != trigger_type:
                primary.service_id = service_id
                primary.trigger_type = trigger_type
                primary.last_cursor = None
                primary.last_event_hash = None
                primary.next_poll_at = None
                primary.consecutive_errors = 0
                primary.last_error_code = None
            primary.poll_interval_sec = poll_interval_sec
            primary.enabled = area.enabled
            for extra in existing_hooks[1:]:
                await self._session.delete(extra)
        else:
            self._session.add(
                Hook(
                    area_id=area.id,
                    service_id=service_id,
                    trigger_type=trigger_type,
                    poll_interval_sec=poll_interval_sec,
                    enabled=area.enabled,
                )
            )

    async def list_by_user(self, user_id: UUID) -> list[WorkflowResponse]:
        rows = await self._session.scalars(select(Area).where(Area.user_id == user_id).order_by(desc(Area.created_at)))
        return [_area_to_response(row) for row in rows]

    async def get_by_id(self, user_id: UUID, area_id: UUID) -> WorkflowResponse | None:
        row = await self._session.scalar(select(Area).where(Area.id == area_id, Area.user_id == user_id))
        return _area_to_response(row) if row is not None else None

    async def create(self, user_id: UUID, workflow: WorkflowCreateRequest) -> WorkflowResponse:
        await self.ensure_user(user_id)
        now = datetime.now(UTC)
        area = Area(
            user_id=user_id,
            name=workflow.name,
            description=workflow.description,
            enabled=workflow.enabled,
            trigger=_serialize_triggers_to_jsonb(workflow.trigger, workflow.extra_triggers),
            condition=(workflow.condition.model_dump(mode="json") if workflow.condition is not None else None),
            reactions=[reaction.model_dump(mode="json") for reaction in workflow.reactions],
            created_at=now,
            updated_at=now,
        )
        self._session.add(area)
        await self._session.flush()
        await self._sync_hook(area, _pick_hook_trigger(workflow.trigger, workflow.extra_triggers))
        await self._session.commit()
        await self._session.refresh(area)
        return _area_to_response(area)

    async def update(
        self,
        user_id: UUID,
        area_id: UUID,
        workflow: WorkflowCreateRequest,
    ) -> WorkflowResponse | None:
        area = await self._session.scalar(select(Area).where(Area.id == area_id, Area.user_id == user_id))
        if area is None:
            return None

        new_trigger = _serialize_triggers_to_jsonb(workflow.trigger, workflow.extra_triggers)
        trigger_changed = area.trigger != new_trigger
        area.name = workflow.name
        area.description = workflow.description
        area.enabled = workflow.enabled
        area.trigger = new_trigger
        area.condition = workflow.condition.model_dump(mode="json") if workflow.condition is not None else None
        area.reactions = [reaction.model_dump(mode="json") for reaction in workflow.reactions]
        area.updated_at = datetime.now(UTC)

        await self._sync_hook(
            area,
            _pick_hook_trigger(workflow.trigger, workflow.extra_triggers),
            reset_cursor=trigger_changed,
        )
        await self._session.commit()
        await self._session.refresh(area)
        return _area_to_response(area)

    async def delete(self, user_id: UUID, area_id: UUID) -> bool:
        area = await self._session.scalar(select(Area).where(Area.id == area_id, Area.user_id == user_id))
        if area is None:
            return False
        await self._session.delete(area)
        await self._session.commit()
        return True

    async def set_enabled(
        self,
        user_id: UUID,
        area_id: UUID,
        enabled: bool,
    ) -> WorkflowResponse | None:
        area = await self._session.scalar(select(Area).where(Area.id == area_id, Area.user_id == user_id))
        if area is None:
            return None

        area.enabled = enabled
        area.updated_at = datetime.now(UTC)
        await self._session.execute(update(Hook).where(Hook.area_id == area.id).values(enabled=enabled))
        await self._session.commit()
        await self._session.refresh(area)
        return _area_to_response(area)

    async def record_run(
        self,
        *,
        area_id: UUID,
        hook_id: UUID | None,
        status: RunStatus,
        steps_count: int,
        trigger_payload: dict[str, Any],
        step_results: list[dict[str, Any]],
        error_code: ErrorCode | None,
        error_message: str | None,
        duration_ms: int,
        idempotency_key: str | None = None,
    ) -> int:
        """Persist a single atomic execution log row and return its integer ID."""
        sanitized_payload = _cap_json_bytes(trigger_payload)
        stored_steps = _prepare_step_results_for_storage(
            step_results,
            status=status,
            error_code=error_code,
            idempotency_key=idempotency_key,
        )
        log_entry = ExecutionLog(
            area_id=area_id,
            hook_id=hook_id,
            status=map_run_status_to_db(status),
            steps_count=steps_count,
            trigger_payload=sanitized_payload if isinstance(sanitized_payload, dict) else {},
            step_results=stored_steps,
            error_message=_cap_error_message(error_message),
            duration_ms=duration_ms,
            executed_at=datetime.now(UTC),
        )
        self._session.add(log_entry)
        await self._session.commit()
        await self._session.refresh(log_entry)
        return int(log_entry.id)

    async def update_run(
        self,
        *,
        log_id: int,
        status: RunStatus,
        steps_count: int,
        step_results: list[dict[str, Any]],
        error_code: ErrorCode | None,
        error_message: str | None,
        duration_ms: int,
        idempotency_key: str | None = None,
    ) -> bool:
        """Update an existing execution log row with final worker outcome."""
        stored_steps = _prepare_step_results_for_storage(
            step_results,
            status=status,
            error_code=error_code,
            idempotency_key=idempotency_key,
        )
        result = await self._session.execute(
            update(ExecutionLog)
            .where(ExecutionLog.id == log_id)
            .values(
                status=map_run_status_to_db(status),
                steps_count=steps_count,
                step_results=stored_steps,
                error_message=_cap_error_message(error_message),
                duration_ms=duration_ms,
                executed_at=datetime.now(UTC),
            )
        )
        await self._session.commit()
        return (result.rowcount or 0) > 0

    async def list_logs(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        limit: int = 20,
        before_id: int | None = None,
    ) -> list[ExecutionLogResponse] | None:
        owned_id = await self._session.scalar(select(Area.id).where(Area.id == area_id, Area.user_id == user_id))
        if owned_id is None:
            return None

        clamped_limit = _clamp_limit(limit)
        stmt = select(ExecutionLog).where(ExecutionLog.area_id == area_id)
        if before_id is not None:
            stmt = stmt.where(ExecutionLog.id < before_id)
        stmt = stmt.order_by(desc(ExecutionLog.executed_at), desc(ExecutionLog.id)).limit(clamped_limit)
        rows = await self._session.scalars(stmt)
        return [_log_to_response(row) for row in rows]


@dataclass
class _InMemoryLogRow:
    id: int
    area_id: UUID
    hook_id: UUID | None
    db_status: str
    steps_count: int
    trigger_payload: dict[str, Any]
    step_results: list[dict[str, Any]]
    error_message: str | None
    duration_ms: int
    executed_at: datetime


class InMemoryWorkflowRepository:
    """In-memory IWorkflowRepository + IExecutionLogSink for fast unit and HTTP route tests."""

    def __init__(self) -> None:
        self._areas: dict[UUID, WorkflowResponse] = {}
        self._hooks: dict[UUID, dict[str, Any]] = {}
        self._logs: list[_InMemoryLogRow] = []
        self._next_log_id: int = 1

    def _sync_hook(self, area: WorkflowResponse) -> None:
        trigger_type, poll_interval_sec = _resolve_hook_params(area.trigger)
        self._hooks[area.id] = {
            "area_id": area.id,
            "service": area.trigger.service,
            "trigger_type": trigger_type,
            "poll_interval_sec": poll_interval_sec,
            "enabled": area.enabled,
        }

    async def list_by_user(self, user_id: UUID) -> list[WorkflowResponse]:
        items = [area for area in self._areas.values() if area.user_id == user_id]
        items.sort(key=lambda item: item.created_at, reverse=True)
        return [item.model_copy(deep=True) for item in items]

    async def get_by_id(self, user_id: UUID, area_id: UUID) -> WorkflowResponse | None:
        area = self._areas.get(area_id)
        if area is None or area.user_id != user_id:
            return None
        return area.model_copy(deep=True)

    async def create(self, user_id: UUID, workflow: WorkflowCreateRequest) -> WorkflowResponse:
        now = datetime.now(UTC)
        area = WorkflowResponse(
            id=uuid4(),
            user_id=user_id,
            name=workflow.name,
            description=workflow.description,
            enabled=workflow.enabled,
            trigger=workflow.trigger.model_copy(deep=True),
            extra_triggers=[t.model_copy(deep=True) for t in workflow.extra_triggers],
            condition=workflow.condition.model_copy(deep=True) if workflow.condition is not None else None,
            reactions=[reaction.model_copy(deep=True) for reaction in workflow.reactions],
            created_at=now,
            updated_at=now,
        )
        self._areas[area.id] = area
        self._sync_hook(area)
        return area.model_copy(deep=True)

    async def update(
        self,
        user_id: UUID,
        area_id: UUID,
        workflow: WorkflowCreateRequest,
    ) -> WorkflowResponse | None:
        existing = self._areas.get(area_id)
        if existing is None or existing.user_id != user_id:
            return None
        updated = WorkflowResponse(
            id=existing.id,
            user_id=existing.user_id,
            name=workflow.name,
            description=workflow.description,
            enabled=workflow.enabled,
            trigger=workflow.trigger.model_copy(deep=True),
            extra_triggers=[t.model_copy(deep=True) for t in workflow.extra_triggers],
            condition=workflow.condition.model_copy(deep=True) if workflow.condition is not None else None,
            reactions=[reaction.model_copy(deep=True) for reaction in workflow.reactions],
            created_at=existing.created_at,
            updated_at=datetime.now(UTC),
        )
        self._areas[area_id] = updated
        self._sync_hook(updated)
        return updated.model_copy(deep=True)

    async def delete(self, user_id: UUID, area_id: UUID) -> bool:
        existing = self._areas.get(area_id)
        if existing is None or existing.user_id != user_id:
            return False
        del self._areas[area_id]
        self._hooks.pop(area_id, None)
        self._logs = [log for log in self._logs if log.area_id != area_id]
        return True

    async def set_enabled(
        self,
        user_id: UUID,
        area_id: UUID,
        enabled: bool,
    ) -> WorkflowResponse | None:
        existing = self._areas.get(area_id)
        if existing is None or existing.user_id != user_id:
            return None
        updated = existing.model_copy(
            update={"enabled": enabled, "updated_at": datetime.now(UTC)},
            deep=True,
        )
        self._areas[area_id] = updated
        if area_id in self._hooks:
            self._hooks[area_id]["enabled"] = enabled
        return updated.model_copy(deep=True)

    async def record_run(
        self,
        *,
        area_id: UUID,
        hook_id: UUID | None,
        status: RunStatus,
        steps_count: int,
        trigger_payload: dict[str, Any],
        step_results: list[dict[str, Any]],
        error_code: ErrorCode | None,
        error_message: str | None,
        duration_ms: int,
        idempotency_key: str | None = None,
    ) -> int:
        sanitized_payload = _cap_json_bytes(trigger_payload)
        stored_steps = _prepare_step_results_for_storage(
            step_results,
            status=status,
            error_code=error_code,
            idempotency_key=idempotency_key,
        )
        log_id = self._next_log_id
        self._next_log_id += 1
        self._logs.append(
            _InMemoryLogRow(
                id=log_id,
                area_id=area_id,
                hook_id=hook_id,
                db_status=map_run_status_to_db(status),
                steps_count=steps_count,
                trigger_payload=sanitized_payload if isinstance(sanitized_payload, dict) else {},
                step_results=stored_steps,
                error_message=_cap_error_message(error_message),
                duration_ms=duration_ms,
                executed_at=datetime.now(UTC),
            )
        )
        return log_id

    async def update_run(
        self,
        *,
        log_id: int,
        status: RunStatus,
        steps_count: int,
        step_results: list[dict[str, Any]],
        error_code: ErrorCode | None,
        error_message: str | None,
        duration_ms: int,
        idempotency_key: str | None = None,
    ) -> bool:
        stored_steps = _prepare_step_results_for_storage(
            step_results,
            status=status,
            error_code=error_code,
            idempotency_key=idempotency_key,
        )
        for row in self._logs:
            if row.id == log_id:
                row.db_status = map_run_status_to_db(status)
                row.steps_count = steps_count
                row.step_results = stored_steps
                row.error_message = _cap_error_message(error_message)
                row.duration_ms = duration_ms
                row.executed_at = datetime.now(UTC)
                return True
        return False

    async def list_logs(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        limit: int = 20,
        before_id: int | None = None,
    ) -> list[ExecutionLogResponse] | None:
        existing = self._areas.get(area_id)
        if existing is None or existing.user_id != user_id:
            return None

        clamped_limit = _clamp_limit(limit)
        matching = [row for row in self._logs if row.area_id == area_id and (before_id is None or row.id < before_id)]
        matching.sort(key=lambda row: (row.executed_at, row.id), reverse=True)
        sliced = matching[:clamped_limit]
        return [
            ExecutionLogResponse(
                id=row.id,
                area_id=row.area_id,
                status=map_db_status_to_api(row.db_status, row.step_results),
                steps_count=row.steps_count,
                trigger_payload=row.trigger_payload,
                step_results=_strip_run_meta(row.step_results),
                error_code=_extract_error_code(row.step_results),
                error_message=row.error_message,
                duration_ms=row.duration_ms,
                executed_at=row.executed_at,
            )
            for row in sliced
        ]
