from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.client import DiscordAPIError
from src.config import get_settings
from src.routes import router


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage a shared async HTTP client across the microservice lifecycle."""
    settings = get_settings()
    if getattr(application.state, "http_client", None) is None:
        async with httpx.AsyncClient(
            timeout=settings.http_timeout_sec,
            follow_redirects=False,
        ) as http_client:
            application.state.http_client = http_client
            yield
            application.state.http_client = None
    else:
        yield


def create_app(http_client: httpx.AsyncClient | None = None) -> FastAPI:
    """Create and configure the Discord connector FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title="AREA Discord Connector Microservice",
        description="Stateless Discord microservice on Epsilon_network (MVP-13).",
        version=settings.service_version,
        lifespan=lifespan,
    )
    if http_client is not None:
        application.state.http_client = http_client

    @application.exception_handler(DiscordAPIError)
    async def handle_discord_api_error(_request: Request, exc: DiscordAPIError) -> JSONResponse:
        headers: dict[str, str] = {}
        if exc.retry_after is not None:
            headers["Retry-After"] = str(exc.retry_after)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=headers,
        )

    application.include_router(router)
    return application


app = create_app()
