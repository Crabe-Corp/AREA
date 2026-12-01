from fastapi import FastAPI

from src.logger.logger import logger as AppLogger
from src.routes import register_routes

log = AppLogger("main")

OPENAPI_TAGS = [
    {"name": "Health", "description": "Service liveness & readiness checks."},
    {"name": "Service Discovery", "description": "AREA /about.json discovery contract."},
    {"name": "Authentication", "description": "Local auth (JWT) and OIDC SSO."},
    {"name": "Services & OAuth2", "description": "External service OAuth2 connections."},
    {"name": "Workflows (AREAs)", "description": "Trigger / Condition / Reaction workflows."},
]


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="AREA Application Server API",
        description=(
            "OpenAPI v3 contract for the AREA automation platform (Epitech Tek3 — MVP)."
        ),
        version="0.2.0",
        openapi_tags=OPENAPI_TAGS,
    )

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
