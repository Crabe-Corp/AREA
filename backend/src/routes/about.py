from fastapi import APIRouter, Request

router = APIRouter(tags=["Discovery"])


@router.get("/about.json")
async def about(request: Request) -> dict:
    """Return service discovery metadata."""
    client_host = request.client.host if request.client else "unknown"
    return {
        "client": {"host": client_host},
        "server": {"current_time": 0, "services": []},
    }
