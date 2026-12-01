from fastapi import APIRouter

from src.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service Health Check",
    description="Returns API liveness status and dependency check states (SYS-HEALTH).",
)
async def health_check() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(
        status="ok",
        version="0.2.0",
        checks={"api": "ok", "database": "pending", "redis": "pending"},
    )
