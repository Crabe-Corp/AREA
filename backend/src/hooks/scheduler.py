import asyncio
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.clients.connectors import ConnectorClient
from src.engine.policies import ICredentialProvider
from src.engine.runner import WorkflowRunner
from src.hooks.config import HookSettings
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.lock import RedisHookLock
from src.hooks.poller import HookPoller, PollOutcome
from src.logger.logger import logger as AppLogger
from src.repositories.hook_repository import HookContext, PostgresHookRepository
from src.repositories.workflow_repository import PostgresWorkflowRepository

log = AppLogger("hooks.scheduler")


@dataclass(frozen=True)
class SchedulerHealthSnapshot:
    """Observable liveness snapshot exposed via /health."""

    enabled: bool
    running: bool
    ticks_total: int
    last_tick_at: datetime | None
    last_error: str | None


class HookScheduler:
    """Background asyncio scheduler periodically claiming and polling due hooks."""

    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession] | Callable[[], async_sessionmaker[AsyncSession]],
        connector_client: ConnectorClient,
        credential_provider: ICredentialProvider,
        redis_client_getter: Callable[[], Any | None],
        settings: HookSettings,
    ) -> None:
        self._session_factory_source = session_factory
        self._connector_client = connector_client
        self._credential_provider = credential_provider
        self._redis_client_getter = redis_client_getter
        self._settings = settings

        self._task: asyncio.Task[None] | None = None
        self._stop_event: asyncio.Event | None = None
        self._ticks_total = 0
        self._last_tick_at: datetime | None = None
        self._last_error: str | None = None

    def _get_session_factory(self) -> async_sessionmaker[AsyncSession]:
        if isinstance(self._session_factory_source, async_sessionmaker):
            return self._session_factory_source
        return self._session_factory_source()

    def snapshot(self) -> SchedulerHealthSnapshot:
        """Return non-sensitive liveness metrics for /health."""
        running = self._task is not None and not self._task.done()
        return SchedulerHealthSnapshot(
            enabled=self._settings.hooks_scheduler_enabled,
            running=running,
            ticks_total=self._ticks_total,
            last_tick_at=self._last_tick_at,
            last_error=self._last_error,
        )

    async def start(self) -> None:
        """Start the background polling loop if enabled and not already running."""
        if not self._settings.hooks_scheduler_enabled:
            log.log("HookScheduler disabled via HOOKS_SCHEDULER_ENABLED=false", "INFO")
            return
        if self._task is not None and not self._task.done():
            return
        self._stop_event = asyncio.Event()
        self._task = asyncio.create_task(self._run_loop(), name="area-hook-scheduler")
        log.log(
            f"HookScheduler started (tick={self._settings.hooks_tick_interval_sec}s, "
            f"concurrency={self._settings.hooks_max_concurrent_polls})",
            "INFO",
        )

    async def stop(self) -> None:
        """Signal graceful shutdown and wait for the polling loop task to finish."""
        if self._stop_event is not None:
            self._stop_event.set()
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        self._stop_event = None
        log.log("HookScheduler stopped", "INFO")

    async def _run_loop(self) -> None:
        assert self._stop_event is not None
        if self._settings.hooks_startup_delay_sec > 0:
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._settings.hooks_startup_delay_sec,
                )
                return
            except TimeoutError:
                pass

        while not self._stop_event.is_set():
            try:
                await self.run_once()
                self._last_error = None
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - supervisor loop must survive unexpected tick errors
                self._last_error = type(exc).__name__
                log.log(f"HookScheduler tick failed ({type(exc).__name__})", "ERROR")

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._settings.hooks_tick_interval_sec,
                )
            except TimeoutError:
                continue

    async def run_once(self, *, now: datetime | None = None) -> list[PollOutcome]:
        """Claim due hooks and poll them concurrently with bounded parallelism."""
        tick_time = (now or datetime.now(UTC)).astimezone(UTC)
        self._ticks_total += 1
        self._last_tick_at = tick_time

        factory = self._get_session_factory()
        async with factory() as claim_session:
            claim_repo = PostgresHookRepository(claim_session)
            due_hooks = await claim_repo.claim_due_hooks(
                limit=self._settings.hooks_batch_size,
                now=tick_time,
                lease_sec=self._settings.hooks_lock_ttl_sec,
            )

        if not due_hooks:
            return []

        semaphore = asyncio.Semaphore(max(1, self._settings.hooks_max_concurrent_polls))

        async def _poll_single(ctx: HookContext) -> PollOutcome:
            async with semaphore:
                return await self._poll_hook_in_fresh_session(ctx, now=tick_time)

        results = await asyncio.gather(*(_poll_single(ctx) for ctx in due_hooks), return_exceptions=True)
        outcomes: list[PollOutcome] = []
        for ctx, item in zip(due_hooks, results, strict=True):
            if isinstance(item, Exception):
                log.log(f"Unhandled error polling hook={ctx.hook_id} ({type(item).__name__})", "ERROR")
                outcomes.append(
                    PollOutcome(
                        hook_id=ctx.hook_id,
                        status="error",
                        error_code="INTERNAL_ERROR",
                    )
                )
            else:
                outcomes.append(item)
        return outcomes

    async def _poll_hook_in_fresh_session(self, ctx: HookContext, *, now: datetime) -> PollOutcome:
        factory = self._get_session_factory()
        async with factory() as session:
            hook_repo = PostgresHookRepository(session)
            workflow_repo = PostgresWorkflowRepository(session)
            redis_client = self._redis_client_getter()
            deduplicator = HybridEventDeduplicator(
                event_store=hook_repo,
                redis_client=redis_client,
                ttl_sec=self._settings.hooks_dedup_ttl_sec,
            )
            runner = WorkflowRunner(
                connector_gateway=self._connector_client,
                credential_provider=self._credential_provider,
            )
            dispatcher = InlineWorkflowDispatcher(runner=runner, log_sink=workflow_repo)
            poller = HookPoller(
                hook_repository=hook_repo,
                connector_gateway=self._connector_client,
                credential_provider=self._credential_provider,
                deduplicator=deduplicator,
                dispatcher=dispatcher,
                hook_lock=RedisHookLock(redis_client, lease_sec=self._settings.hooks_lock_ttl_sec),
                max_backoff_sec=self._settings.hooks_max_backoff_sec,
            )
            return await poller.poll_hook(ctx, now=now)
