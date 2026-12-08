from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol
from uuid import UUID, uuid4

from sqlalchemy import and_, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models.services import Service
from src.db.models.workflows import Area, Hook, HookEvent
from src.hooks.deduplicator import EventSource, IHookEventStore
from src.schemas.workflows import (
    ConditionSpec,
    ReactionSpec,
    TriggerSpec,
    WorkflowCreateRequest,
)

TriggerType = Literal["poll", "webhook"]


@dataclass(frozen=True)
class HookContext:
    """Detached snapshot of a Hook together with its owning Area and Service metadata."""

    hook_id: UUID
    area_id: UUID
    user_id: UUID
    service_id: UUID
    service_name: str
    trigger_type: TriggerType
    poll_interval_sec: int
    enabled: bool
    area_enabled: bool
    service_enabled: bool
    last_cursor: str | None
    last_event_hash: str | None
    webhook_secret_encrypted: str | None
    webhook_secret_nonce: str | None
    webhook_secret_hash: str | None
    last_polled_at: datetime | None
    next_poll_at: datetime | None
    consecutive_errors: int
    last_error_code: str | None
    created_at: datetime
    workflow: WorkflowCreateRequest

    @property
    def is_active(self) -> bool:
        return self.enabled and self.area_enabled and self.service_enabled

    @property
    def has_webhook_secret(self) -> bool:
        return bool(self.webhook_secret_encrypted and self.webhook_secret_nonce)


class IHookRepository(IHookEventStore, Protocol):
    """Repository abstraction for hook queries, polling state updates, and deduplication events."""

    async def get_by_area(self, user_id: UUID, area_id: UUID) -> HookContext | None:
        """Return the hook belonging to an owned AREA, or None."""
        ...

    async def get_by_id(self, hook_id: UUID) -> HookContext | None:
        """Return a hook context by hook_id (used by public webhook endpoints and workers)."""
        ...

    async def claim_due_hooks(
        self,
        *,
        limit: int,
        now: datetime,
        lease_sec: int = 45,
    ) -> list[HookContext]:
        """Atomically claim up to `limit` due polling hooks using row-level locking."""
        ...

    async def update_poll_success(
        self,
        hook_id: UUID,
        *,
        next_cursor: str | None,
        last_event_hash: str | None,
        polled_at: datetime,
        next_poll_at: datetime,
    ) -> None:
        """Persist updated cursor and reset error counters after a successful poll."""
        ...

    async def update_poll_failure(
        self,
        hook_id: UUID,
        *,
        error_code: str,
        polled_at: datetime,
        next_poll_at: datetime,
    ) -> None:
        """Increment consecutive error count and schedule backoff retry without losing cursor."""
        ...

    async def update_last_event_hash(self, hook_id: UUID, *, last_event_hash: str) -> None:
        """Record the most recently processed event hash (used by webhook ingestion)."""
        ...

    async def configure_hook(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        trigger_type: TriggerType | None = None,
        poll_interval_sec: int | None = None,
        enabled: bool | None = None,
    ) -> HookContext | None:
        """Update hook configuration for an owned AREA, or return None if not found."""
        ...

    async def rotate_webhook_secret(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        encrypted_secret: str,
        nonce: str,
        secret_hash: str,
    ) -> HookContext | None:
        """Persist a newly encrypted webhook secret for an owned AREA hook."""
        ...


def _rows_to_context(hook: Hook, area: Area, service: Service) -> HookContext:
    trigger_type: TriggerType = "webhook" if hook.trigger_type == "webhook" else "poll"
    workflow = WorkflowCreateRequest(
        name=area.name,
        description=area.description or "",
        enabled=area.enabled,
        trigger=TriggerSpec.model_validate(area.trigger),
        condition=ConditionSpec.model_validate(area.condition) if area.condition is not None else None,
        reactions=[ReactionSpec.model_validate(item) for item in area.reactions],
    )
    return HookContext(
        hook_id=hook.id,
        area_id=area.id,
        user_id=area.user_id,
        service_id=service.id,
        service_name=service.name,
        trigger_type=trigger_type,
        poll_interval_sec=hook.poll_interval_sec,
        enabled=hook.enabled,
        area_enabled=area.enabled,
        service_enabled=service.is_enabled,
        last_cursor=hook.last_cursor,
        last_event_hash=hook.last_event_hash,
        webhook_secret_encrypted=hook.webhook_secret_encrypted,
        webhook_secret_nonce=hook.webhook_secret_nonce,
        webhook_secret_hash=hook.webhook_secret_hash,
        last_polled_at=hook.last_polled_at,
        next_poll_at=hook.next_poll_at,
        consecutive_errors=hook.consecutive_errors,
        last_error_code=hook.last_error_code,
        created_at=hook.created_at,
        workflow=workflow,
    )


class PostgresHookRepository:
    """Async SQLAlchemy implementation of IHookRepository."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_area(self, user_id: UUID, area_id: UUID) -> HookContext | None:
        stmt = (
            select(Hook, Area, Service)
            .join(Area, Area.id == Hook.area_id)
            .join(Service, Service.id == Hook.service_id)
            .where(Area.id == area_id, Area.user_id == user_id)
            .limit(1)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        return _rows_to_context(row[0], row[1], row[2])

    async def get_by_id(self, hook_id: UUID) -> HookContext | None:
        stmt = (
            select(Hook, Area, Service)
            .join(Area, Area.id == Hook.area_id)
            .join(Service, Service.id == Hook.service_id)
            .where(Hook.id == hook_id)
            .limit(1)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        return _rows_to_context(row[0], row[1], row[2])

    async def claim_due_hooks(
        self,
        *,
        limit: int,
        now: datetime,
        lease_sec: int = 45,
    ) -> list[HookContext]:
        due_condition = or_(
            and_(Hook.next_poll_at.is_not(None), Hook.next_poll_at <= now),
            and_(Hook.next_poll_at.is_(None), Hook.last_polled_at.is_(None)),
            and_(Hook.next_poll_at.is_(None), Hook.last_polled_at <= now),
        )
        stmt = (
            select(Hook, Area, Service)
            .join(Area, Area.id == Hook.area_id)
            .join(Service, Service.id == Hook.service_id)
            .where(
                Hook.enabled.is_(True),
                Area.enabled.is_(True),
                Service.is_enabled.is_(True),
                Hook.trigger_type == "poll",
                due_condition,
            )
            .order_by(Hook.next_poll_at.asc().nullsfirst(), Hook.last_polled_at.asc().nullsfirst())
            .limit(max(1, limit))
            .with_for_update(of=Hook, skip_locked=True)
        )
        rows = (await self._session.execute(stmt)).all()
        claimed: list[HookContext] = []
        lease_until = now + timedelta(seconds=max(5, lease_sec))
        for hook, area, service in rows:
            # Double-check interval when next_poll_at has not yet been seeded
            if hook.next_poll_at is None and hook.last_polled_at is not None:
                due_at = hook.last_polled_at + timedelta(seconds=hook.poll_interval_sec)
                if due_at > now:
                    hook.next_poll_at = due_at
                    continue
            hook.next_poll_at = lease_until
            claimed.append(_rows_to_context(hook, area, service))

        if rows:
            await self._session.commit()
        return claimed

    async def update_poll_success(
        self,
        hook_id: UUID,
        *,
        next_cursor: str | None,
        last_event_hash: str | None,
        polled_at: datetime,
        next_poll_at: datetime,
    ) -> None:
        values: dict[str, object] = {
            "last_polled_at": polled_at,
            "next_poll_at": next_poll_at,
            "consecutive_errors": 0,
            "last_error_code": None,
        }
        if next_cursor is not None:
            values["last_cursor"] = next_cursor
        if last_event_hash is not None:
            values["last_event_hash"] = last_event_hash
        await self._session.execute(update(Hook).where(Hook.id == hook_id).values(**values))
        await self._session.commit()

    async def update_poll_failure(
        self,
        hook_id: UUID,
        *,
        error_code: str,
        polled_at: datetime,
        next_poll_at: datetime,
    ) -> None:
        await self._session.execute(
            update(Hook)
            .where(Hook.id == hook_id)
            .values(
                last_polled_at=polled_at,
                next_poll_at=next_poll_at,
                consecutive_errors=Hook.consecutive_errors + 1,
                last_error_code=error_code,
            )
        )
        await self._session.commit()

    async def update_last_event_hash(self, hook_id: UUID, *, last_event_hash: str) -> None:
        await self._session.execute(
            update(Hook).where(Hook.id == hook_id).values(last_event_hash=last_event_hash)
        )
        await self._session.commit()

    async def configure_hook(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        trigger_type: TriggerType | None = None,
        poll_interval_sec: int | None = None,
        enabled: bool | None = None,
    ) -> HookContext | None:
        stmt = (
            select(Hook, Area, Service)
            .join(Area, Area.id == Hook.area_id)
            .join(Service, Service.id == Hook.service_id)
            .where(Area.id == area_id, Area.user_id == user_id)
            .limit(1)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        hook, area, service = row[0], row[1], row[2]
        if trigger_type is not None:
            hook.trigger_type = trigger_type
            if trigger_type == "poll":
                hook.next_poll_at = None
        if poll_interval_sec is not None:
            hook.poll_interval_sec = poll_interval_sec
        if enabled is not None:
            hook.enabled = enabled
        await self._session.commit()
        await self._session.refresh(hook)
        return _rows_to_context(hook, area, service)

    async def rotate_webhook_secret(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        encrypted_secret: str,
        nonce: str,
        secret_hash: str,
    ) -> HookContext | None:
        stmt = (
            select(Hook, Area, Service)
            .join(Area, Area.id == Hook.area_id)
            .join(Service, Service.id == Hook.service_id)
            .where(Area.id == area_id, Area.user_id == user_id)
            .limit(1)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        hook, area, service = row[0], row[1], row[2]
        hook.webhook_secret_encrypted = encrypted_secret
        hook.webhook_secret_nonce = nonce
        hook.webhook_secret_hash = secret_hash
        await self._session.commit()
        await self._session.refresh(hook)
        return _rows_to_context(hook, area, service)

    async def claim_event(
        self,
        *,
        hook_id: UUID,
        event_hash: str,
        event_id: str,
        source: EventSource,
    ) -> int | None:
        stmt = (
            pg_insert(HookEvent)
            .values(
                hook_id=hook_id,
                event_hash=event_hash,
                event_id=event_id,
                source=source,
                received_at=datetime.now(UTC),
            )
            .on_conflict_do_nothing(constraint="uq_hook_events_hook_hash")
            .returning(HookEvent.id)
        )
        result = await self._session.execute(stmt)
        row_id = result.scalar_one_or_none()
        await self._session.commit()
        return int(row_id) if row_id is not None else None

    async def attach_execution_log(self, hook_event_id: int, execution_log_id: int) -> None:
        await self._session.execute(
            update(HookEvent)
            .where(HookEvent.id == hook_event_id)
            .values(execution_log_id=execution_log_id)
        )
        await self._session.commit()


class InMemoryHookRepository:
    """In-memory implementation of IHookRepository for fast, isolated tests."""

    def __init__(self) -> None:
        self._hooks: dict[UUID, HookContext] = {}
        self._area_index: dict[UUID, UUID] = {}
        self._events: dict[tuple[UUID, str], int] = {}
        self._event_logs: dict[int, int] = {}
        self._next_event_id = 1

    def add_hook(self, ctx: HookContext) -> HookContext:
        self._hooks[ctx.hook_id] = ctx
        self._area_index[ctx.area_id] = ctx.hook_id
        return ctx

    def register_for_workflow(
        self,
        *,
        area_id: UUID,
        user_id: UUID,
        workflow: WorkflowCreateRequest,
        trigger_type: TriggerType = "poll",
        poll_interval_sec: int = 60,
        hook_id: UUID | None = None,
    ) -> HookContext:
        resolved_hook_id = hook_id or self._area_index.get(area_id) or uuid4()
        existing = self._hooks.get(resolved_hook_id)
        ctx = HookContext(
            hook_id=resolved_hook_id,
            area_id=area_id,
            user_id=user_id,
            service_id=existing.service_id if existing else uuid4(),
            service_name=workflow.trigger.service,
            trigger_type=trigger_type,
            poll_interval_sec=poll_interval_sec,
            enabled=workflow.enabled,
            area_enabled=workflow.enabled,
            service_enabled=True,
            last_cursor=existing.last_cursor if existing else None,
            last_event_hash=existing.last_event_hash if existing else None,
            webhook_secret_encrypted=existing.webhook_secret_encrypted if existing else None,
            webhook_secret_nonce=existing.webhook_secret_nonce if existing else None,
            webhook_secret_hash=existing.webhook_secret_hash if existing else None,
            last_polled_at=existing.last_polled_at if existing else None,
            next_poll_at=existing.next_poll_at if existing else None,
            consecutive_errors=existing.consecutive_errors if existing else 0,
            last_error_code=existing.last_error_code if existing else None,
            created_at=existing.created_at if existing else datetime.now(UTC),
            workflow=workflow,
        )
        return self.add_hook(ctx)

    async def get_by_area(self, user_id: UUID, area_id: UUID) -> HookContext | None:
        hook_id = self._area_index.get(area_id)
        if hook_id is None:
            return None
        ctx = self._hooks.get(hook_id)
        if ctx is None or ctx.user_id != user_id:
            return None
        return ctx

    async def get_by_id(self, hook_id: UUID) -> HookContext | None:
        return self._hooks.get(hook_id)

    async def claim_due_hooks(
        self,
        *,
        limit: int,
        now: datetime,
        lease_sec: int = 45,
    ) -> list[HookContext]:
        claimed: list[HookContext] = []
        lease_until = now + timedelta(seconds=max(5, lease_sec))
        for hook_id, ctx in list(self._hooks.items()):
            if not ctx.is_active or ctx.trigger_type != "poll":
                continue
            if ctx.next_poll_at is not None:
                is_due = ctx.next_poll_at <= now
            elif ctx.last_polled_at is None:
                is_due = True
            else:
                is_due = ctx.last_polled_at + timedelta(seconds=ctx.poll_interval_sec) <= now
            if not is_due:
                continue
            self._hooks[hook_id] = replace(ctx, next_poll_at=lease_until)
            claimed.append(ctx)
            if len(claimed) >= limit:
                break
        return claimed

    async def update_poll_success(
        self,
        hook_id: UUID,
        *,
        next_cursor: str | None,
        last_event_hash: str | None,
        polled_at: datetime,
        next_poll_at: datetime,
    ) -> None:
        ctx = self._hooks.get(hook_id)
        if ctx is None:
            return
        self._hooks[hook_id] = replace(
            ctx,
            last_cursor=next_cursor if next_cursor is not None else ctx.last_cursor,
            last_event_hash=last_event_hash if last_event_hash is not None else ctx.last_event_hash,
            last_polled_at=polled_at,
            next_poll_at=next_poll_at,
            consecutive_errors=0,
            last_error_code=None,
        )

    async def update_poll_failure(
        self,
        hook_id: UUID,
        *,
        error_code: str,
        polled_at: datetime,
        next_poll_at: datetime,
    ) -> None:
        ctx = self._hooks.get(hook_id)
        if ctx is None:
            return
        self._hooks[hook_id] = replace(
            ctx,
            last_polled_at=polled_at,
            next_poll_at=next_poll_at,
            consecutive_errors=ctx.consecutive_errors + 1,
            last_error_code=error_code,
        )

    async def update_last_event_hash(self, hook_id: UUID, *, last_event_hash: str) -> None:
        ctx = self._hooks.get(hook_id)
        if ctx is None:
            return
        self._hooks[hook_id] = replace(ctx, last_event_hash=last_event_hash)

    async def configure_hook(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        trigger_type: TriggerType | None = None,
        poll_interval_sec: int | None = None,
        enabled: bool | None = None,
    ) -> HookContext | None:
        ctx = await self.get_by_area(user_id, area_id)
        if ctx is None:
            return None
        updated = replace(
            ctx,
            trigger_type=trigger_type if trigger_type is not None else ctx.trigger_type,
            poll_interval_sec=poll_interval_sec if poll_interval_sec is not None else ctx.poll_interval_sec,
            enabled=enabled if enabled is not None else ctx.enabled,
            next_poll_at=None if trigger_type == "poll" else ctx.next_poll_at,
        )
        self._hooks[ctx.hook_id] = updated
        return updated

    async def rotate_webhook_secret(
        self,
        user_id: UUID,
        area_id: UUID,
        *,
        encrypted_secret: str,
        nonce: str,
        secret_hash: str,
    ) -> HookContext | None:
        ctx = await self.get_by_area(user_id, area_id)
        if ctx is None:
            return None
        updated = replace(
            ctx,
            webhook_secret_encrypted=encrypted_secret,
            webhook_secret_nonce=nonce,
            webhook_secret_hash=secret_hash,
        )
        self._hooks[ctx.hook_id] = updated
        return updated

    async def claim_event(
        self,
        *,
        hook_id: UUID,
        event_hash: str,
        event_id: str,
        source: EventSource,
    ) -> int | None:
        _ = (event_id, source)
        key = (hook_id, event_hash)
        if key in self._events:
            return None
        row_id = self._next_event_id
        self._next_event_id += 1
        self._events[key] = row_id
        return row_id

    async def attach_execution_log(self, hook_event_id: int, execution_log_id: int) -> None:
        self._event_logs[hook_event_id] = execution_log_id
