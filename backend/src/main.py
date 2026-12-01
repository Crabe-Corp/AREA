from fastapi import FastAPI

from src.logger.logger import logger as AppLogger
from src.routes import register_routes

log = AppLogger("main")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(title="AREA API")

    @application.get("/")
    async def root() -> dict[str, str]:
        log.log("Root endpoint accessed", "INFO")
        return {"message": "Hello World", "status": "success"}

    register_routes(application)
    return application


app = create_app()
