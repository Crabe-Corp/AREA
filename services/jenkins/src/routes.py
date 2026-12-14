from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.client import JenkinsRestClient
from src.config import JenkinsServiceSettings, get_settings
from src.schemas import (
    ExecuteReactionRequest,
    ExecuteReactionResponse,
    HealthResponse,
    PollActionRequest,
    PollActionResponse,
    ServiceManifest,
    VerifyCredentialsRequest,
    VerifyCredentialsResponse,
    WebhookParseRequest,
    WebhookParseResponse,
)
from src.security import verify_internal_token
from src.service import JenkinsConnectorService, build_manifest

router = APIRouter()


def get_connector_service(request: Request) -> JenkinsConnectorService:
    """Resolve the Jenkins connector service using the app's shared AsyncClient."""
    client = JenkinsRestClient(http_client=request.app.state.http_client)
    return JenkinsConnectorService(client=client)


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health(
    settings: Annotated[JenkinsServiceSettings, Depends(get_settings)],
) -> HealthResponse:
    """Return microservice liveness status."""
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.service_version,
    )


@router.get("/manifest", response_model=ServiceManifest, tags=["Discovery"])
async def manifest() -> ServiceManifest:
    """Return Jenkins Service Discovery manifest (2 Actions + 1 REAction)."""
    return build_manifest()


@router.post(
    "/credentials/verify",
    response_model=VerifyCredentialsResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["Credentials"],
)
async def verify_credentials(
    payload: VerifyCredentialsRequest,
    service: Annotated[JenkinsConnectorService, Depends(get_connector_service)],
) -> VerifyCredentialsResponse:
    """Verify user-configured Jenkins URL, username, and API token."""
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
    service: Annotated[JenkinsConnectorService, Depends(get_connector_service)],
) -> PollActionResponse:
    """Poll a Jenkins Action using user-supplied credentials."""
    if action_name == "build_finished":
        return await service.poll_build_finished(payload)
    if action_name == "deployment_started":
        return await service.poll_deployment_started(payload)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Unknown Jenkins action: '{action_name}'.",
    )


@router.post(
    "/webhooks/parse",
    response_model=WebhookParseResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["Webhooks"],
)
async def parse_webhook(
    payload: WebhookParseRequest,
    service: Annotated[JenkinsConnectorService, Depends(get_connector_service)],
) -> WebhookParseResponse:
    """Normalize an incoming Jenkins webhook payload."""
    if payload.action_name not in {"build_finished", "deployment_started"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown Jenkins webhook action: '{payload.action_name}'.",
        )
    return await service.parse_webhook(payload)


@router.post(
    "/reactions/{reaction_name}/execute",
    response_model=ExecuteReactionResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["REActions"],
)
async def execute_reaction(
    reaction_name: str,
    payload: ExecuteReactionRequest,
    service: Annotated[JenkinsConnectorService, Depends(get_connector_service)],
) -> ExecuteReactionResponse:
    """Execute a Jenkins REAction using user-supplied credentials."""
    if reaction_name != "trigger_job":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown Jenkins reaction: '{reaction_name}'.",
        )
    return await service.execute_trigger_job(payload)
