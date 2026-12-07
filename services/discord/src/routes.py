from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.client import DiscordRestClient
from src.config import DiscordServiceSettings, get_settings
from src.schemas import (
    ExecuteReactionRequest,
    ExecuteReactionResponse,
    HealthResponse,
    PollActionRequest,
    PollActionResponse,
    ServiceManifest,
    VerifyCredentialsRequest,
    VerifyCredentialsResponse,
)
from src.security import verify_internal_token
from src.service import DiscordConnectorService, build_manifest

router = APIRouter()


def get_connector_service(
    request: Request,
    settings: Annotated[DiscordServiceSettings, Depends(get_settings)],
) -> DiscordConnectorService:
    """Resolve the Discord connector service using the app's shared AsyncClient."""
    client = DiscordRestClient(
        http_client=request.app.state.http_client,
        base_url=settings.discord_api_base_url,
    )
    return DiscordConnectorService(client=client)


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health(
    settings: Annotated[DiscordServiceSettings, Depends(get_settings)],
) -> HealthResponse:
    """Return microservice liveness status."""
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.service_version,
    )


@router.get("/manifest", response_model=ServiceManifest, tags=["Discovery"])
async def manifest() -> ServiceManifest:
    """Return Discord Service Discovery manifest (1 Action + 1 REAction)."""
    return build_manifest()


@router.post(
    "/credentials/verify",
    response_model=VerifyCredentialsResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["Credentials"],
)
async def verify_credentials(
    payload: VerifyCredentialsRequest,
    service: Annotated[DiscordConnectorService, Depends(get_connector_service)],
) -> VerifyCredentialsResponse:
    """Verify a user-configured Discord Bot Token."""
    return await service.verify_credentials(payload.credentials)


@router.post(
    "/actions/{action_name}/poll",
    response_model=PollActionResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["Actions"],
)
async def poll_action(
    action_name: str,
    payload: PollActionRequest,
    service: Annotated[DiscordConnectorService, Depends(get_connector_service)],
) -> PollActionResponse:
    """Poll a Discord Action using user-supplied credentials."""
    if action_name != "new_message":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown Discord action: '{action_name}'.",
        )
    return await service.poll_new_messages(payload)


@router.post(
    "/reactions/{reaction_name}/execute",
    response_model=ExecuteReactionResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["REActions"],
)
async def execute_reaction(
    reaction_name: str,
    payload: ExecuteReactionRequest,
    service: Annotated[DiscordConnectorService, Depends(get_connector_service)],
) -> ExecuteReactionResponse:
    """Execute a Discord REAction using user-supplied credentials."""
    if reaction_name != "send_message":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown Discord reaction: '{reaction_name}'.",
        )
    return await service.execute_send_message(payload)
