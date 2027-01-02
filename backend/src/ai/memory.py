import json
import time
from typing import Any

from redis.exceptions import RedisError

from src.logger.logger import logger as AppLogger

log = AppLogger("ai.memory")


class AIMemoryStore:
    """Bounded per-session conversation buffer for AI Agent nodes.

    Uses Redis when available and falls back to an in-memory TTL store for offline/unit tests.
    Only PII-masked messages should ever be appended to this store.
    """

    def __init__(self, redis_client: Any | None = None, *, ttl_sec: int = 3600) -> None:
        self._redis = redis_client
        self._ttl_sec = ttl_sec
        self._memory: dict[str, tuple[float, list[dict[str, str]]]] = {}

    @staticmethod
    def build_key(user_scope: str, session_id: str) -> str:
        safe_user = "".join(ch for ch in user_scope if ch.isalnum() or ch in ("-", "_"))[:64] or "anon"
        safe_session = "".join(ch for ch in session_id if ch.isalnum() or ch in ("-", "_", ":"))[:96] or "default"
        return f"area:ai:memory:{safe_user}:{safe_session}"

    async def get_history(self, key: str, *, max_messages: int = 20) -> list[dict[str, str]]:
        """Return up to the last max_messages turns stored for key."""
        limit = max(2, max_messages)
        if self._redis is not None:
            try:
                raw = await self._redis.get(key)
                if raw:
                    text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
                    parsed = json.loads(text)
                    if isinstance(parsed, list):
                        return [m for m in parsed[-limit:] if isinstance(m, dict)]
            except (RedisError, OSError, ValueError) as exc:
                log.log(f"Redis memory read failed, falling back to in-memory buffer: {exc}", "WARNING")
        entry = self._memory.get(key)
        if entry is None:
            return []
        expires_at, messages = entry
        if time.monotonic() > expires_at:
            self._memory.pop(key, None)
            return []
        return [dict(m) for m in messages[-limit:]]

    async def append_turn(
        self,
        key: str,
        *,
        user_content: str,
        assistant_content: str,
        max_messages: int = 20,
    ) -> list[dict[str, str]]:
        """Append a masked (user, assistant) message pair and trim to max_messages."""
        limit = max(2, max_messages)
        history = await self.get_history(key, max_messages=limit)
        history.append({"role": "user", "content": user_content})
        history.append({"role": "assistant", "content": assistant_content})
        trimmed = history[-limit:]
        if self._redis is not None:
            try:
                await self._redis.set(key, json.dumps(trimmed), ex=self._ttl_sec)
                return trimmed
            except (RedisError, OSError, ValueError) as exc:
                log.log(f"Redis memory write failed, falling back to in-memory buffer: {exc}", "WARNING")
        self._memory[key] = (time.monotonic() + self._ttl_sec, [dict(m) for m in trimmed])
        return trimmed

    async def clear(self, key: str) -> None:
        """Delete stored conversation history for key."""
        self._memory.pop(key, None)
        if self._redis is not None:
            try:
                await self._redis.delete(key)
            except (RedisError, OSError) as exc:
                log.log(f"Redis memory delete failed: {exc}", "WARNING")
