import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Protocol
from uuid import UUID

from redis.exceptions import RedisError

from src.logger.logger import logger as AppLogger

log = AppLogger("hooks.lock")

_RELEASE_LOCK_LUA = """
if redis.call("get", KEYS[1]) == ARGV[1] then
    return redis.call("del", KEYS[1])
else
    return 0
end
"""


class IHookLock(Protocol):
    """Distributed lock preventing concurrent polling of the same hook across replicas."""

    @asynccontextmanager
    def acquire(self, hook_id: UUID) -> AsyncIterator[bool]:
        """Yield True if lock was acquired (or degraded safely), False if already locked."""
        ...


def _lock_redis_key(hook_id: UUID) -> str:
    return f"area:hook:lock:{hook_id}"


class RedisHookLock:
    """Redis SET NX EX distributed lock with safe Lua token-verified release."""

    def __init__(self, redis_client: Any | None = None, *, lease_sec: int = 45) -> None:
        self._redis = redis_client
        self._lease_sec = lease_sec

    @asynccontextmanager
    async def acquire(self, hook_id: UUID) -> AsyncIterator[bool]:
        if self._redis is None:
            yield True
            return

        key = _lock_redis_key(hook_id)
        owner_token = secrets.token_hex(16)
        acquired = False
        try:
            acquired = bool(await self._redis.set(key, owner_token, nx=True, ex=self._lease_sec))
        except (RedisError, OSError) as exc:
            log.log(
                f"Redis hook lock unavailable, proceeding with DB row lock ({type(exc).__name__})",
                "WARNING",
            )
            yield True
            return

        if not acquired:
            yield False
            return

        try:
            yield True
        finally:
            try:
                await self._redis.eval(_RELEASE_LOCK_LUA, 1, key, owner_token)
            except (RedisError, OSError):
                pass


class NoOpHookLock:
    """In-process lock stub for single-worker unit tests."""

    @asynccontextmanager
    async def acquire(self, hook_id: UUID) -> AsyncIterator[bool]:
        _ = hook_id
        yield True
