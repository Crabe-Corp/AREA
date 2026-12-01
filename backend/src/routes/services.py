from fastapi import APIRouter, HTTPException, status

from src.schemas.common import ErrorResponse, MessageResponse
from src.schemas.services import OAuthAuthorizeResponse, ServiceConnectionStatus

router = APIRouter(
    prefix="/api/v1/services",
    tags=["Services & OAuth2"],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Service not found"},
    },
)


def _not_implemented() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint defined in OpenAPI contract; implementation pending.",
    )


@router.get(
    "",
    response_model=list[ServiceConnectionStatus],
    summary="List services and user connection status (MVP-09)",
)
async def list_services() -> list[ServiceConnectionStatus]:
    raise _not_implemented()


@router.get(
    "/{service}/authorize",
    response_model=OAuthAuthorizeResponse,
    summary="Start OAuth2 / PKCE authorization for a service (MVP-09)",
)
async def authorize_service(service: str) -> OAuthAuthorizeResponse:
    raise _not_implemented()


@router.get(
    "/{service}/callback",
    response_model=MessageResponse,
    summary="Handle OAuth2 callback and store encrypted token (MVP-09)",
)
async def service_callback(service: str, code: str, state: str) -> MessageResponse:
    raise _not_implemented()


@router.delete(
    "/{service}",
    response_model=MessageResponse,
    summary="Revoke and disconnect a service (MVP-09)",
)
async def disconnect_service(service: str) -> MessageResponse:
    raise _not_implemented()
