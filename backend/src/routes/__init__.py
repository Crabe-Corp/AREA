from fastapi import FastAPI

from src.routes.about import router as about_router
from src.routes.auth import router as auth_router
from src.routes.credentials import router as credentials_router
from src.routes.health import router as health_router
from src.routes.hooks import router as hooks_router
from src.routes.services import router as services_router
from src.routes.webhooks import router as webhooks_router
from src.routes.workflows import router as workflows_router

ROUTERS = [
    health_router,
    about_router,
    auth_router,
    services_router,
    credentials_router,
    workflows_router,
    hooks_router,
    webhooks_router,
]


def register_routes(app: FastAPI) -> None:
    """Attach all application routers to the FastAPI instance."""
    for router in ROUTERS:
        app.include_router(router)
