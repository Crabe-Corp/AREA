import time
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from src.clients.connectors import ConnectorClient, get_connector_client
from src.schemas.about import AboutResponse

router = APIRouter(tags=["Service Discovery"])


@router.get(
    "/about.json",
    response_model=AboutResponse,
    summary="Service Discovery Endpoint",
    description=(
        "Returns client IP, server Unix timestamp, and all registered services "
        "with their available trigger actions and reactions."
    ),
)
@router.get("/about", response_model=AboutResponse, include_in_schema=False)
async def about(
    request: Request,
    connectors: Annotated[ConnectorClient, Depends(get_connector_client)],
) -> AboutResponse:
    """Return AREA Service Discovery metadata aggregated from connector microservices."""
    client_host = request.client.host if request.client else "127.0.0.1"
    if client_host in ("::1", "localhost"):
        client_host = "127.0.0.1"

    services = await connectors.discover_about_services()
    return AboutResponse(
        client={"host": client_host},
        server={"current_time": int(time.time()), "services": services},
    )
