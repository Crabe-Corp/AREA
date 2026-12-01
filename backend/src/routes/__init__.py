from fastapi import FastAPI

from src.routes.about import router as about_router
from src.routes.health import router as health_router

ROUTERS = [
    health_router,
    about_router,
]


def register_routes(app: FastAPI) -> None:
    """Attach all application routers to the FastAPI instance."""
    for router in ROUTERS:
        app.include_router(router)
