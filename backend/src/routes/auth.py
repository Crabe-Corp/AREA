from fastapi import APIRouter, HTTPException, status

from src.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileResponse,
)
from src.schemas.common import ErrorResponse, MessageResponse

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
    responses={
        400: {"model": ErrorResponse, "description": "Bad request"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
    },
)


def _not_implemented() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint defined in OpenAPI contract; implementation pending.",
    )


@router.post(
    "/register",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a local user (MVP-07)",
)
async def register(payload: RegisterRequest) -> MessageResponse:
    raise _not_implemented()


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with email and password (MVP-07)",
)
async def login(payload: LoginRequest) -> TokenResponse:
    raise _not_implemented()


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token (MVP-07)",
)
async def refresh_token(payload: RefreshRequest) -> TokenResponse:
    raise _not_implemented()


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Get current authenticated user profile",
)
async def get_me() -> UserProfileResponse:
    raise _not_implemented()


@router.get(
    "/oidc/{provider}",
    response_model=TokenResponse,
    summary="OIDC SSO login callback (MVP-08: google | github)",
)
async def oidc_callback(provider: str, code: str, state: str) -> TokenResponse:
    raise _not_implemented()
