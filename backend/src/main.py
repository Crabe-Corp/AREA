import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.clients.connectors import get_connector_client
from src.db.session import dispose_engine, get_session_factory
from src.dependencies.auth import get_credential_provider
from src.hooks.config import HookSettings, get_hook_settings
from src.hooks.redis_client import close_redis_client, get_redis_client
from src.hooks.scheduler import HookScheduler
from src.logger.logger import logger as AppLogger
from src.routes import register_routes

log = AppLogger("main")

OPENAPI_TAGS = [
    {"name": "Health", "description": "Service liveness & readiness checks."},
    {"name": "Service Discovery", "description": "AREA /about.json discovery contract."},
    {"name": "Authentication", "description": "Local auth (JWT) and OIDC SSO."},
    {"name": "Services & OAuth2", "description": "External service OAuth2 connections."},
    {"name": "Workflows (AREAs)", "description": "Trigger / Condition / Reaction workflows."},
    {"name": "Hooks & Webhooks", "description": "Autonomous polling hooks and HMAC webhooks (MVP-11)."},
]


def _build_scheduler(settings: HookSettings) -> HookScheduler:
    return HookScheduler(
        session_factory=get_session_factory,
        connector_client=get_connector_client(),
        credential_provider=get_credential_provider(),
        redis_client_getter=lambda: get_redis_client(settings),
        settings=settings,
    )


def create_app(*, enable_scheduler: bool | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    base_settings = get_hook_settings()
    settings = (
        base_settings.model_copy(update={"hooks_scheduler_enabled": enable_scheduler})
        if enable_scheduler is not None
        else base_settings
    )
    scheduler = _build_scheduler(settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        """Manage hook scheduler, Redis pool, HTTP pools, and database engine lifecycle."""
        application.state.hook_scheduler = scheduler
        await scheduler.start()
        try:
            yield
        finally:
            await scheduler.stop()
            await close_redis_client()
            await get_connector_client().aclose()
            await dispose_engine()

    application = FastAPI(
        title="AREA Application Server API",
        description=("OpenAPI v3 contract for the AREA automation platform (Epitech Tek3 — MVP)."),
        version="0.2.0",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )
    default_origins = (
        "http://localhost:8081,http://localhost:3000,http://localhost:5173,"
        "http://127.0.0.1:8081,http://127.0.0.1:3000,http://127.0.0.1:5173"
    )
    cors_origins = [
        origin.strip() for origin in os.getenv("CORS_ALLOW_ORIGINS", default_origins).split(",") if origin.strip()
    ]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.state.hook_scheduler = scheduler

    @application.get("/", tags=["Health"], summary="API Root")
    async def root() -> dict[str, str]:
        log.log("Root endpoint accessed", "INFO")
        return {
            "status": "ok",
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "about": "/about.json",
            "health": "/health",
        }

    register_routes(application)
    return application


app = create_app()
