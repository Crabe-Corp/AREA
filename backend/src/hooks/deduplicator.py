from dataclasses import dataclass
from typing import Any, Literal, Protocol
from uuid import UUID

from redis.exceptions import RedisError

from src.logger.logger import logger as AppLogger

log = AppLogger("hooks.deduplicator")

EventSource = Literal["poll", "webhook", "schedule"]
DeduplicationLayer = Literal["claimed", "claimed_degraded", "redis_duplicate", "db_duplicate"]


@dataclass(frozen=True)
class DeduplicationResult:
    """Outcome of attempting to claim a trigger event for a specific hook."""

    claimed: bool
    hook_event_id: int | None
    layer: DeduplicationLayer


class IHookEventStore(Protocol):
    """Durable PostgreSQL backing store for hook event deduplication."""

    async def claim_event(
        self,
        *,
        hook_id: UUID,
        event_hash: str,
        event_id: str,
        source: EventSource,
    ) -> int | None:
        """Insert a (hook_id, event_hash) row atomically; return row ID if new, None if duplicate."""
        ...

    async def attach_execution_log(self, hook_event_id: int, execution_log_id: int) -> None:
        """Associate a persisted execution log ID with a claimed hook event."""
        ...


class IEventDeduplicator(Protocol):
    """Abstraction for two-level event deduplication (Redis fast-path + DB source of truth)."""

    async def try_claim(
        self,
        *,
        hook_id: UUID,
        event_hash: str,
        event_id: str,
        source: EventSource,
    ) -> DeduplicationResult:
        """Atomically claim an event if unseen for `hook_id`, otherwise mark as duplicate."""
        ...

    async def attach_execution_log(self, hook_event_id: int | None, execution_log_id: int) -> None:
        """Link an execution log back to its deduplication record when applicable."""
        ...


def _dedup_redis_key(hook_id: UUID, event_hash: str) -> str:
    return f"area:hook:dedup:{hook_id}:{event_hash}"


class HybridEventDeduplicator:
    """Two-tier deduplicator: Redis SET NX EX fast-path + PostgreSQL UNIQUE durable check.

    If Redis is unavailable, degrades gracefully to PostgreSQL-only deduplication without crashing.
    """

    def __init__(
        self,
        event_store: IHookEventStore,
        redis_client: Any | None = None,
        *,
        ttl_sec: int = 604_800,
    ) -> None:
        self._event_store = event_store
        self._redis = redis_client
        self._ttl_sec = ttl_sec

    async def try_claim(
        self,
        *,
        hook_id: UUID,
        event_hash: str,
        event_id: str,
        source: EventSource,
    ) -> DeduplicationResult:
        redis_key = _dedup_redis_key(hook_id, event_hash)
        redis_claimed = False
        redis_degraded = False

        if self._redis is not None:
            try:
                was_set = await self._redis.set(redis_key, "1", nx=True, ex=self._ttl_sec)
                if not was_set:
                    return DeduplicationResult(
                        claimed=False,
                        hook_event_id=None,
                        layer="redis_duplicate",
                    )
                redis_claimed = True
            except (RedisError, OSError) as exc:
                redis_degraded = True
                log.log(
                    f"Redis deduplication unavailable, falling back to PostgreSQL ({type(exc).__name__})",
                    "WARNING",
                )
        else:
            redis_degraded = True

        try:
            hook_event_id = await self._event_store.claim_event(
                hook_id=hook_id,
                event_hash=event_hash,
                event_id=event_id,
                source=source,
            )
        except Exception:
            if redis_claimed and self._redis is not None:
                try:
                    await self._redis.delete(redis_key)
                except (RedisError, OSError):
                    pass
            raise

        if hook_event_id is None:
            return DeduplicationResult(
                claimed=False,
                hook_event_id=None,
                layer="db_duplicate",
            )

        return DeduplicationResult(
            claimed=True,
            hook_event_id=hook_event_id,
            layer="claimed_degraded" if redis_degraded else "claimed",
        )

    async def attach_execution_log(self, hook_event_id: int | None, execution_log_id: int) -> None:
        if hook_event_id is None:
            return
        await self._event_store.attach_execution_log(hook_event_id, execution_log_id)


class InMemoryEventDeduplicator:
    """In-memory deduplicator for isolated unit tests."""

    def __init__(self) -> None:
        self._seen: dict[tuple[UUID, str], int] = {}
        self._log_links: dict[int, int] = {}
        self._next_id = 1

    async def try_claim(
        self,
        *,
        hook_id: UUID,
        event_hash: str,
        event_id: str,
        source: EventSource,
    ) -> DeduplicationResult:
        _ = (event_id, source)
        key = (hook_id, event_hash)
        if key in self._seen:
            return DeduplicationResult(claimed=False, hook_event_id=None, layer="db_duplicate")
        row_id = self._next_id
        self._next_id += 1
        self._seen[key] = row_id
        return DeduplicationResult(claimed=True, hook_event_id=row_id, layer="claimed")

    async def attach_execution_log(self, hook_event_id: int | None, execution_log_id: int) -> None:
        if hook_event_id is not None:
            self._log_links[hook_event_id] = execution_log_id
