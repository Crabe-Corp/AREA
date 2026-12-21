from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError

from src.auth.config import AuthSettings, get_auth_settings
from src.auth.dependencies import get_current_user
from src.auth.email import EmailSender, get_email_sender
from src.auth.oidc import (
    GoogleOidcClient,
    OidcConfigurationError,
    OidcExchangeError,
    get_google_oidc_client,
)
from src.auth.repository import AuthRepository, get_auth_repository
from src.auth.sec_auth import (
    AuthRateLimiter,
    OidcStateReplayStore,
    is_valid_pkce_challenge,
    validate_redirect_uri,
    verify_pkce_s256,
)
from src.auth.security import (
    InvalidAccessTokenError,
    create_access_token,
    create_oidc_state_token,
    decode_oidc_state_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    verify_password,
)
from src.db.models.auth import User
from src.logger.logger import logger as AppLogger
from src.schemas.auth import (
    GdprExportResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResendVerificationRequest,
    TokenResponse,
    UserProfileResponse,
    VerifyEmailRequest,
)
from src.schemas.common import ErrorResponse, MessageResponse
from src.schemas.services import OAuthAuthorizeResponse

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


def _client_metadata(request: Request) -> tuple[str | None, str | None]:
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None
    return user_agent, ip_address


_rate_limiter = AuthRateLimiter()
_replay_store = OidcStateReplayStore()
_auth_log = AppLogger("auth.routes")


async def _enforce_rate_limit(scope: str, request: Request, settings: AuthSettings) -> None:
    client_ip = request.client.host if request.client else "unknown"
    retry_after = await _rate_limiter.check(scope, client_ip, settings)
    if retry_after is not None:
        _auth_log.log(
            f"SEC-AUTH rate_limit_blocked scope={scope} ip={client_ip} retry_after={retry_after}s",
            "WARNING",
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please retry later.",
            headers={"Retry-After": str(retry_after)},
        )


async def _issue_token_pair(
    *,
    user: User,
    request: Request,
    repo: AuthRepository,
    settings: AuthSettings,
) -> TokenResponse:
    now = datetime.now(UTC)
    access_token = create_access_token(user.id, user.role, settings=settings)
    raw_refresh_token = generate_opaque_token()
    user_agent, ip_address = _client_metadata(request)

    await repo.create_session(
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh_token),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_seconds,
    )


@router.post(
    "/register",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a local user (MVP-07)",
    responses={
        409: {"model": ErrorResponse, "description": "Email already registered"},
        429: {"model": ErrorResponse, "description": "Too many registration attempts"},
    },
)
async def register(
    payload: RegisterRequest,
    request: Request,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
) -> MessageResponse:
    settings = get_auth_settings()
    await _enforce_rate_limit("register", request, settings)
    normalized_email = str(payload.email).lower().strip()
    existing_user = await repo.get_user_by_email(normalized_email)
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    raw_verify_token = generate_opaque_token()
    expires_at = datetime.now(UTC) + timedelta(hours=settings.email_verify_expire_hours)

    try:
        user = await repo.create_user_with_verification_token(
            name=payload.name.strip(),
            email=normalized_email,
            password_hash=hash_password(payload.password),
            locale=payload.locale,
            token_hash=hash_token(raw_verify_token),
            token_expires_at=expires_at,
        )
    except IntegrityError as exc:
        await repo.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    email_sender.send_verification_email(
        email=user.email,
        name=user.name,
        token=raw_verify_token,
        locale=user.locale,
    )
    return MessageResponse(message="Account created. Please verify your email before logging in.")


@router.post(
    "/verify",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify a local user email address (MVP-07)",
)
async def verify_email(
    payload: VerifyEmailRequest,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> MessageResponse:
    now = datetime.now(UTC)
    token_record = await repo.get_verification_token(hash_token(payload.token))
    if token_record is None or token_record.used_at is not None or token_record.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token.",
        )

    user = await repo.get_user_by_id(token_record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token.",
        )

    await repo.mark_email_verified(
        user=user,
        token_record=token_record,
        verified_at=now,
    )
    return MessageResponse(message="Email verified successfully.")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Resend email verification link (MVP-07)",
    responses={429: {"model": ErrorResponse, "description": "Too many verification requests"}},
)
async def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
) -> MessageResponse:
    settings = get_auth_settings()
    await _enforce_rate_limit("resend_verification", request, settings)
    normalized_email = str(payload.email).lower().strip()
    user = await repo.get_user_by_email(normalized_email)
    if user is not None and user.is_active and not user.is_verified:
        now = datetime.now(UTC)
        raw_verify_token = generate_opaque_token()
        await repo.replace_verification_token(
            user_id=user.id,
            token_hash=hash_token(raw_verify_token),
            expires_at=now + timedelta(hours=settings.email_verify_expire_hours),
            invalidated_at=now,
        )
        email_sender.send_verification_email(
            email=user.email,
            name=user.name,
            token=raw_verify_token,
            locale=user.locale,
        )

    return MessageResponse(
        message="If an unverified account exists for this email, a new verification link has been sent."
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with email and password (MVP-07)",
    responses={
        403: {"model": ErrorResponse, "description": "Account unverified or disabled"},
        429: {"model": ErrorResponse, "description": "Too many login attempts"},
    },
)
async def login(
    payload: LoginRequest,
    request: Request,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> TokenResponse:
    settings = get_auth_settings()
    await _enforce_rate_limit("login", request, settings)
    normalized_email = str(payload.email).lower().strip()
    user = await repo.get_user_by_email(normalized_email)
    if user is None or user.password_hash is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email address is not verified.",
        )

    if password_needs_rehash(user.password_hash):
        await repo.update_password_hash(
            user=user,
            new_password_hash=hash_password(payload.password),
        )

    settings = get_auth_settings()

    return await _issue_token_pair(
        user=user,
        request=request,
        repo=repo,
        settings=settings,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token with refresh-token rotation (MVP-07)",
)
async def refresh_token(
    payload: RefreshRequest,
    request: Request,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> TokenResponse:
    now = datetime.now(UTC)
    session = await repo.get_session_by_refresh_hash(hash_token(payload.refresh_token))
    if session is None or session.revoked_at is not None or session.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await repo.get_user_by_id(session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or does not exist.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    settings = get_auth_settings()
    new_access_token = create_access_token(user.id, user.role, settings=settings)
    new_raw_refresh = generate_opaque_token()
    user_agent, ip_address = _client_metadata(request)

    await repo.rotate_session(
        old_session=session,
        revoked_at=now,
        new_refresh_token_hash=hash_token(new_raw_refresh),
        new_expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        user_agent=user_agent,
        ip_address=ip_address,
    )

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_raw_refresh,
        token_type="bearer",
        expires_in=settings.access_token_expire_seconds,
    )


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Get current authenticated user profile (MVP-07)",
)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserProfileResponse:
    return UserProfileResponse.model_validate(current_user)


@router.get(
    "/me/export",
    response_model=GdprExportResponse,
    summary="Export all personal data for the authenticated user (SEC-GDPR)",
)
async def export_me(
    current_user: Annotated[User, Depends(get_current_user)],
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> GdprExportResponse:
    payload = await repo.export_user_gdpr_data(user=current_user)
    return GdprExportResponse.model_validate(payload)


@router.delete(
    "/me",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Permanently delete authenticated user account and all personal data (SEC-GDPR)",
)
async def delete_me(
    current_user: Annotated[User, Depends(get_current_user)],
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> MessageResponse:
    await repo.delete_user(user=current_user)
    return MessageResponse(message="Account and all associated personal data have been permanently deleted.")


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke refresh token session (MVP-07)",
)
async def logout(
    payload: LogoutRequest,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> MessageResponse:
    session = await repo.get_session_by_refresh_hash(hash_token(payload.refresh_token))
    if session is not None and session.revoked_at is None:
        await repo.revoke_session(session=session, revoked_at=datetime.now(UTC))
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/oidc/{provider}/authorize",
    response_model=OAuthAuthorizeResponse,
    summary="Start OIDC SSO authorization flow (MVP-08: google | github)",
)
async def oidc_authorize(
    provider: str,
    oidc_client: Annotated[GoogleOidcClient, Depends(get_google_oidc_client)],
    redirect_uri: str | None = None,
    code_challenge: str | None = None,
    code_challenge_method: str | None = None,
) -> OAuthAuthorizeResponse:
    if provider == "github":
        raise _not_implemented()
    if provider != "google":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported OIDC provider: {provider}",
        )

    settings = get_auth_settings()
    validated_redirect: str | None = None
    if redirect_uri is not None:
        try:
            validated_redirect = validate_redirect_uri(redirect_uri, settings)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    effective_method: str | None = None
    if code_challenge is not None:
        effective_method = code_challenge_method or "S256"
        if effective_method != "S256":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PKCE code_challenge_method=S256 is supported.",
            )
        if not is_valid_pkce_challenge(code_challenge):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PKCE code_challenge format.",
            )
    elif code_challenge_method is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="code_challenge is required when code_challenge_method is provided.",
        )

    state = create_oidc_state_token(
        provider="google",
        settings=settings,
        code_challenge=code_challenge,
        redirect_uri=validated_redirect,
    )
    try:
        authorization_url = oidc_client.build_authorization_url(
            settings,
            state,
            code_challenge=code_challenge,
            code_challenge_method=effective_method,
            redirect_uri=validated_redirect,
        )
    except OidcConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return OAuthAuthorizeResponse(authorization_url=authorization_url, state=state)


@router.get(
    "/oidc/{provider}",
    response_model=TokenResponse,
    summary="OIDC SSO login callback (MVP-08: google | github)",
)
async def oidc_callback(
    provider: str,
    code: str,
    state: str,
    request: Request,
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
    oidc_client: Annotated[GoogleOidcClient, Depends(get_google_oidc_client)],
    code_verifier: str | None = None,
    redirect_uri: str | None = None,
) -> TokenResponse:
    if provider == "github":
        raise _not_implemented()
    if provider != "google":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported OIDC provider: {provider}",
        )

    settings = get_auth_settings()
    try:
        state_claims = decode_oidc_state_token(state, expected_provider="google", settings=settings)
    except InvalidAccessTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OIDC state.",
        ) from exc

    nonce = str(state_claims.get("nonce", ""))
    ttl_seconds = settings.oidc_state_expire_minutes * 60
    if not nonce or not await _replay_store.consume_nonce(nonce, ttl_seconds):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OIDC state has already been used.",
        )

    bound_redirect = state_claims.get("redirect_uri")
    effective_redirect: str | None = None
    if redirect_uri is not None:
        try:
            effective_redirect = validate_redirect_uri(redirect_uri, settings)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        if isinstance(bound_redirect, str) and effective_redirect != bound_redirect:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OIDC redirect_uri mismatch.",
            )
    elif isinstance(bound_redirect, str):
        effective_redirect = bound_redirect

    bound_challenge = state_claims.get("code_challenge")
    if isinstance(bound_challenge, str) and bound_challenge:
        if not code_verifier or not verify_pkce_s256(code_verifier, bound_challenge):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing PKCE code_verifier.",
            )

    try:
        profile = await oidc_client.exchange_code(
            code,
            settings,
            code_verifier=code_verifier,
            redirect_uri=effective_redirect,
        )
    except OidcConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except OidcExchangeError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    if not profile.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Google email address is not verified.",
        )

    user = await repo.find_or_create_oidc_user(
        provider="google",
        provider_user_id=profile.provider_user_id,
        email=profile.email,
        name=profile.name,
        email_verified=profile.email_verified,
    )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    return await _issue_token_pair(
        user=user,
        request=request,
        repo=repo,
        settings=settings,
    )
