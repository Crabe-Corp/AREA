from datetime import UTC, datetime
from typing import Any

from redis.exceptions import RedisError

from src.ai.errors import AIQuotaExceededError
from src.logger.logger import logger as AppLogger

log = AppLogger("ai.quota")


class AIQuotaTracker:
    """Per-user daily call counter enforcing bounded AI costs."""

    def __init__(self, redis_client: Any | None = None) -> None:
        self._redis = redis_client
        self._memory: dict[str, int] = {}

    @staticmethod
    def _quota_key(user_scope: str) -> str:
        day = datetime.now(UTC).strftime("%Y-%m-%d")
        return f"area:ai:quota:{day}:{user_scope}"

    async def consume(self, user_scope: str, *, daily_limit: int) -> int:
        """Increment and validate daily call count for `user_scope`. Returns current count."""
        if daily_limit <= 0:
            raise AIQuotaExceededError(daily_limit)
        key = self._quota_key(user_scope)

        if self._redis is not None:
            try:
                count = int(await self._redis.incr(key))
                if count == 1:
                    await self._redis.expire(key, 86400)
                if count > daily_limit:
                    raise AIQuotaExceededError(daily_limit)
                return count
            except AIQuotaExceededError:
                raise
            except (RedisError, OSError, ValueError) as exc:
                log.log(
                    f"Redis quota update failed, falling back to in-memory quota: {exc}",
                    "WARNING",
                )

        current = self._memory.get(key, 0) + 1
        self._memory[key] = current
        if current > daily_limit:
            raise AIQuotaExceededError(daily_limit)
        return current

    def clear_memory(self) -> None:
        """Reset in-memory counters (used in tests)."""
        self._memory.clear()
