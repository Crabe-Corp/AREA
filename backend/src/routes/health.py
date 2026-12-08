from fastapi import APIRouter, Request

from src.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service Health Check",
    description="Returns API liveness status and dependency check states (SYS-HEALTH).",
)
async def health_check(request: Request) -> HealthResponse:
    """Return service health status including hook scheduler state."""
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

    return HealthResponse(
        status="ok",
        version="0.2.0",
        checks={
            "api": "ok",
            "database": "pending",
            "redis": "pending",
            "hooks_scheduler": scheduler_status,
        },
    )
