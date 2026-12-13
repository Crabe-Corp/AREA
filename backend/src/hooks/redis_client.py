from redis.asyncio import Redis
from redis.exceptions import RedisError

from src.hooks.config import HookSettings, get_hook_settings

_redis_client: Redis | None = None


def get_redis_client(settings: HookSettings | None = None) -> Redis:
    """Return the shared async Redis client (lazy-initialized)."""
    global _redis_client
    if _redis_client is None:
        cfg = settings or get_hook_settings()
        _redis_client = Redis.from_url(
            cfg.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=cfg.redis_socket_timeout_sec,
            socket_timeout=cfg.redis_socket_timeout_sec,
        )
    return _redis_client


async def check_redis_health(client: Redis | None = None) -> bool:
    """Return True if Redis responds to PING within the configured timeout."""
    target = client or get_redis_client()
    try:
        return bool(await target.ping())
    except (RedisError, OSError):
        return False


async def close_redis_client() -> None:
    """Close and clear the shared async Redis connection pool on shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
