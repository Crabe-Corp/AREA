import asyncio
from functools import lru_cache

import httpx
from fastapi import APIRouter, Request
from pydantic_settings import BaseSettings, SettingsConfigDict
from redis.exceptions import RedisError

from src.clients.connectors import get_connector_client
from src.db.session import check_db_health
from src.hooks.redis_client import check_redis_health, get_redis_client
from src.schemas.common import HealthResponse
from src.worker import WORKER_HEARTBEAT_KEY

router = APIRouter(tags=["Health"])


class HealthSettings(BaseSettings):
    """Target endpoints and timeouts for /health dependency checks."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    smtp_host: str | None = None
    smtp_port: int = 1025
    client_web_url: str = "http://client_web:80"
    reverse_proxy_host: str = "reverse_proxy"
    reverse_proxy_port: int = 80
    health_check_timeout_sec: float = 1.0


@lru_cache
def get_health_settings() -> HealthSettings:
    """Return cached HealthSettings loaded from environment variables."""
    return HealthSettings()


async def _check_tcp(host: str, port: int, timeout_sec: float) -> str:
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout_sec)
        writer.close()
        await writer.wait_closed()
        return "ok"
    except (OSError, TimeoutError):
        return "error"


async def _check_http(url: str, timeout_sec: float) -> str:
    timeout = httpx.Timeout(timeout_sec, connect=min(timeout_sec, 0.5))
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            return "ok" if 200 <= response.status_code < 400 else "error"
    except (httpx.HTTPError, TimeoutError):
        return "error"


async def _check_database(timeout_sec: float) -> str:
    try:
        return "ok" if await asyncio.wait_for(check_db_health(), timeout=timeout_sec) else "error"
    except (OSError, TimeoutError):
        return "error"


async def _check_redis(timeout_sec: float) -> str:
    try:
        return "ok" if await asyncio.wait_for(check_redis_health(), timeout=timeout_sec) else "error"
    except (OSError, TimeoutError):
        return "error"


async def _check_connector(service_name: str, timeout_sec: float) -> str:
    try:
        ok = await asyncio.wait_for(get_connector_client().check_health(service_name), timeout=timeout_sec)
        return "ok" if ok else "error"
    except (OSError, TimeoutError):
        return "error"


async def _check_mailpit(settings: HealthSettings) -> str:
    host = (settings.smtp_host or "").strip()
    if not host:
        return "disabled"
    return await _check_tcp(host, settings.smtp_port, settings.health_check_timeout_sec)


async def _check_worker(redis_status: str, timeout_sec: float) -> str:
    if redis_status != "ok":
        return "unknown"
    try:
        alive = await asyncio.wait_for(get_redis_client().exists(WORKER_HEARTBEAT_KEY), timeout=timeout_sec)
        return "ok" if alive else "stopped"
    except (RedisError, OSError, TimeoutError):
        return "error"


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service Health Check",
    description="Returns API liveness status and dependency check states (SYS-HEALTH).",
)
async def health_check(request: Request) -> HealthResponse:
    """Return service health status including all Docker dependencies and background workers."""
    settings = get_health_settings()
    timeout = settings.health_check_timeout_sec

    scheduler = getattr(request.app.state, "hook_scheduler", None)
    scheduler_status = "disabled"
    if scheduler is not None:
        snap = scheduler.snapshot()
        if not snap.enabled:
            scheduler_status = "disabled"
        elif snap.running:
            scheduler_status = "ok"
        else:
            scheduler_status = "stopped"

    (
        db_status,
        redis_status,
        discord_status,
        github_status,
        jenkins_status,
        mailpit_status,
        web_status,
        proxy_status,
    ) = await asyncio.gather(
        _check_database(timeout),
        _check_redis(timeout),
        _check_connector("discord", timeout),
        _check_connector("github", timeout),
        _check_connector("jenkins", timeout),
        _check_mailpit(settings),
        _check_http(settings.client_web_url, timeout),
        _check_tcp(settings.reverse_proxy_host, settings.reverse_proxy_port, timeout),
    )

    worker_status = await _check_worker(redis_status, timeout)

    checks = {
        "api": "ok",
        "database": db_status,
        "redis": redis_status,
        "hooks_scheduler": scheduler_status,
        "worker": worker_status,
        "svc_discord": discord_status,
        "svc_github": github_status,
        "svc_jenkins": jenkins_status,
        "mailpit": mailpit_status,
        "client_web": web_status,
        "reverse_proxy": proxy_status,
    }
    overall_status = "ok" if all(state in ("ok", "disabled") for state in checks.values()) else "degraded"

    return HealthResponse(
        status=overall_status,
        version="0.2.0",
        checks=checks,
    )
