from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from src.client import JenkinsAPIError
from src.config import get_settings
from src.routes import router
from src.security import SSRFBlockedError, SSRFProtectedTransport


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage a shared async HTTP client across the microservice lifecycle."""
    settings = get_settings()
    if getattr(application.state, "http_client", None) is None:
        async with httpx.AsyncClient(
            timeout=settings.http_timeout_sec,
            follow_redirects=False,
            transport=SSRFProtectedTransport(),
        ) as http_client:
            application.state.http_client = http_client
            yield
            application.state.http_client = None
    else:
        yield


def create_app(http_client: httpx.AsyncClient | None = None) -> FastAPI:
    """Create and configure the Jenkins connector FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title="AREA Jenkins Connector Microservice",
        description="Stateless Jenkins microservice on Epsilon_network (MVP-14).",
        version=settings.service_version,
        lifespan=lifespan,
    )
    if http_client is not None:
        application.state.http_client = http_client

    @application.exception_handler(JenkinsAPIError)
    async def handle_jenkins_api_error(_request: Request, exc: JenkinsAPIError) -> JSONResponse:
        headers: dict[str, str] = {}
        if exc.retry_after is not None:
            headers["Retry-After"] = str(exc.retry_after)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=headers,
        )

    @application.exception_handler(SSRFBlockedError)
    async def handle_ssrf_blocked(_request: Request, exc: SSRFBlockedError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": str(exc)},
        )

    @application.exception_handler(ValidationError)
    async def handle_validation_error(_request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exc.errors(include_url=False, include_context=False)},
        )

    application.include_router(router)
    return application


app = create_app()
