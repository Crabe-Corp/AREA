from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.client import GitHubRestClient
from src.config import GitHubServiceSettings, get_settings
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
from src.service import GitHubConnectorService, build_manifest

router = APIRouter()


def get_connector_service(
    request: Request,
    settings: Annotated[GitHubServiceSettings, Depends(get_settings)],
) -> GitHubConnectorService:
    """Resolve the GitHub connector service using the app's shared AsyncClient."""
    client = GitHubRestClient(
        http_client=request.app.state.http_client,
        base_url=settings.github_api_base_url,
    )
    return GitHubConnectorService(client=client)


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health(
    settings: Annotated[GitHubServiceSettings, Depends(get_settings)],
) -> HealthResponse:
    """Return microservice liveness status."""
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.service_version,
    )


@router.get("/manifest", response_model=ServiceManifest, tags=["Discovery"])
async def manifest() -> ServiceManifest:
    """Return GitHub Service Discovery manifest (2 Actions + 2 REActions)."""
    return build_manifest()


@router.post(
    "/credentials/verify",
    response_model=VerifyCredentialsResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["Credentials"],
)
async def verify_credentials(
    payload: VerifyCredentialsRequest,
    service: Annotated[GitHubConnectorService, Depends(get_connector_service)],
) -> VerifyCredentialsResponse:
    """Verify a user-configured GitHub OAuth2/PAT token."""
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
    service: Annotated[GitHubConnectorService, Depends(get_connector_service)],
) -> PollActionResponse:
    """Poll a GitHub Action using user-supplied credentials."""
    if action_name == "pull_request_opened":
        return await service.poll_pull_requests(payload)
    if action_name == "issue_created":
        return await service.poll_issues(payload)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Unknown GitHub action: '{action_name}'.",
    )


@router.post(
    "/webhooks/parse",
    response_model=WebhookParseResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["Webhooks"],
)
async def parse_webhook(
    payload: WebhookParseRequest,
    service: Annotated[GitHubConnectorService, Depends(get_connector_service)],
) -> WebhookParseResponse:
    """Verify HMAC-SHA256 signature and normalize a GitHub webhook delivery."""
    return service.parse_webhook(payload)


@router.post(
    "/reactions/{reaction_name}/execute",
    response_model=ExecuteReactionResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["REActions"],
)
async def execute_reaction(
    reaction_name: str,
    payload: ExecuteReactionRequest,
    service: Annotated[GitHubConnectorService, Depends(get_connector_service)],
) -> ExecuteReactionResponse:
    """Execute a GitHub REAction using user-supplied credentials."""
    if reaction_name == "create_issue":
        return await service.execute_create_issue(payload)
    if reaction_name == "comment_pr_or_issue":
        return await service.execute_comment_pr_or_issue(payload)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Unknown GitHub reaction: '{reaction_name}'.",
    )
