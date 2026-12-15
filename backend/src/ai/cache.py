import hashlib
import json
import time
from typing import Any

from redis.exceptions import RedisError

from src.logger.logger import logger as AppLogger

log = AppLogger("ai.cache")


class AICache:
    """Deterministic prompt/response cache preventing duplicate outbound LLM calls.

    Uses Redis when available and falls back to an in-memory TTL store for offline/unit tests.
    """

    def __init__(self, redis_client: Any | None = None, *, ttl_sec: int = 3600) -> None:
        self._redis = redis_client
        self._ttl_sec = ttl_sec
        self._memory: dict[str, tuple[float, dict[str, Any]]] = {}

    @staticmethod
    def build_key(
        *,
        provider: str,
        model: str,
        system_prompt: str,
        prompt: str,
        output_keys: tuple[str, ...],
        temperature: float,
    ) -> str:
        raw = json.dumps(
            {
                "provider": provider,
                "model": model,
                "system_prompt": system_prompt,
                "prompt": prompt,
                "output_keys": list(output_keys),
                "temperature": temperature,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return f"area:ai:cache:{digest}"

    async def get(self, key: str) -> dict[str, Any] | None:
        if self._redis is not None:
            try:
                raw = await self._redis.get(key)
                if raw:
                    text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
                    return json.loads(text)
            except (RedisError, OSError, ValueError) as exc:
                log.log(
                    f"Redis cache read failed, falling back to in-memory cache: {exc}",
                    "WARNING",
                )
        entry = self._memory.get(key)
        if entry is None:
            return None
        expires_at, payload = entry
        if time.monotonic() > expires_at:
            self._memory.pop(key, None)
            return None
        return dict(payload)

    async def set(self, key: str, payload: dict[str, Any]) -> None:
        if self._redis is not None:
            try:
                await self._redis.set(key, json.dumps(payload), ex=self._ttl_sec)
                return
            except (RedisError, OSError, ValueError) as exc:
                log.log(
                    f"Redis cache write failed, falling back to in-memory cache: {exc}",
                    "WARNING",
                )
        self._memory[key] = (time.monotonic() + self._ttl_sec, dict(payload))

    def clear_memory(self) -> None:
        """Clear the in-memory cache (used in tests)."""
        self._memory.clear()
