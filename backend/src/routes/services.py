import json
import re
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user
from src.db.models.auth import User
from src.db.models.services import OAuthToken, Service
from src.db.session import get_db
from src.engine.catalog import SERVICE_DEFINITIONS
from src.schemas.common import ErrorResponse, MessageResponse
from src.schemas.services import (
    OAuthAuthorizeResponse,
    OAuthProviderConfigResponse,
    OAuthProviderConfigUpdate,
    ServiceConnectionStatus,
    ServiceCredentialsUpdate,
)
from src.security.ssrf import SSRFBlockedError, validate_outbound_url
from src.services.credentials import (
    aad_for_user_token,
    encode_refresh_token,
    parse_stored_scopes,
)
from src.services.crypto import TokenCipherNotConfiguredError
from src.services.oauth_providers import (
    ServiceOAuthClient,
    ServiceOAuthExchangeError,
    ServiceOAuthNotConfiguredError,
    ServiceOAuthSettings,
    ServiceOAuthStateError,
    UnsupportedOAuthServiceError,
    create_service_oauth_state,
    decode_service_oauth_state,
    get_service_oauth_client,
    get_service_oauth_settings,
    resolve_oauth_provider,
)

_SERVICE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

router = APIRouter(
    prefix="/api/v1/services",
    tags=["Services & OAuth2"],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Service not found"},
    },
)


def _normalize_service_slug(service: str) -> str:
    slug = service.strip().lower()
    if not _SERVICE_SLUG_RE.match(slug):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid service identifier (use lowercase letters, digits, '-' or '_').",
        )
    return slug


def _extract_db_oauth_override(row: Service | None) -> dict[str, Any] | None:
    if row is None or not isinstance(row.service_metadata, dict):
        return None
    raw = row.service_metadata.get("oauth_config")
    return raw if isinstance(raw, dict) else None


def _build_provider_config_response(
    *,
    service: str,
    display_name: str,
    settings: ServiceOAuthSettings,
    db_override: dict[str, Any] | None,
) -> OAuthProviderConfigResponse:
    try:
        provider = resolve_oauth_provider(service, settings=settings, db_override=db_override)
    except UnsupportedOAuthServiceError:
        return OAuthProviderConfigResponse(
            service=service,
            display_name=display_name,
            redirect_uri=settings.redirect_uri_for(service, db_override=db_override),
            source="none",
        )

    prefix = service.upper().replace("-", "_")
    db_id = str((db_override or {}).get("client_id") or "").strip()
    env_id = (settings.get_env_value(f"{prefix}_CLIENT_ID") or "").strip()
    client_id = db_id if db_id and not db_id.startswith("[PUT_") else ("" if env_id.startswith("[PUT_") else env_id)

    has_db_secret = bool(
        db_override and db_override.get("encrypted_client_secret") and db_override.get("client_secret_nonce")
    )
    env_secret = (settings.get_env_value(f"{prefix}_CLIENT_SECRET") or "").strip()
    has_env_secret = bool(env_secret and not env_secret.startswith("[PUT_"))
    has_client_secret = has_db_secret or has_env_secret

    try:
        settings.credentials_for(service, db_override=db_override)
        configured = True
    except (ServiceOAuthNotConfiguredError, TokenCipherNotConfiguredError):
        configured = False

    return OAuthProviderConfigResponse(
        service=provider.service,
        display_name=display_name,
        authorize_url=provider.authorize_url,
        token_url=provider.token_url,
        redirect_uri=settings.redirect_uri_for(service, db_override=db_override),
        scopes=list(provider.scopes),
        token_auth_method=provider.token_auth_method,
        supports_refresh=provider.supports_refresh,
        extra_authorize_params=dict(provider.extra_authorize_params),
        client_id=client_id,
        has_client_secret=has_client_secret,
        configured=configured,
        source=provider.source,
    )


@router.get(
    "",
    response_model=list[ServiceConnectionStatus],
    summary="List services and user connection status (MVP-09)",
)
async def list_services(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ServiceConnectionStatus]:
    db_services = list((await db.execute(select(Service).where(Service.is_enabled.is_(True)))).scalars().all())
    db_by_name = {svc.name: svc for svc in db_services}

    active_tokens = list(
        (
            await db.execute(
                select(OAuthToken)
                .where(
                    OAuthToken.user_id == current_user.id,
                    OAuthToken.revoked_at.is_(None),
                )
                .order_by(OAuthToken.updated_at.desc())
            )
        )
        .scalars()
        .all()
    )
    token_by_service_id: dict[Any, OAuthToken] = {}
    for tok in active_tokens:
        token_by_service_id.setdefault(tok.service_id, tok)

    results: list[ServiceConnectionStatus] = []
    seen: set[str] = set()

    for name, definition in SERVICE_DEFINITIONS.items():
        seen.add(name)
        db_row = db_by_name.get(name)
        tok = token_by_service_id.get(db_row.id) if db_row else None
        results.append(
            ServiceConnectionStatus(
                service=name,
                display_name=db_row.display_name if db_row else definition.display_name,
                auth_type=db_row.auth_type if db_row else definition.auth_type,
                connected=tok is not None,
                scopes=parse_stored_scopes(tok.scopes) if tok else [],
                expires_at=tok.expires_at if tok else None,
            )
        )

    for name, db_row in sorted(db_by_name.items()):
        if name in seen:
            continue
        tok = token_by_service_id.get(db_row.id)
        results.append(
            ServiceConnectionStatus(
                service=name,
                display_name=db_row.display_name,
                auth_type=db_row.auth_type,
                connected=tok is not None,
                scopes=parse_stored_scopes(tok.scopes) if tok else [],
                expires_at=tok.expires_at if tok else None,
            )
        )

    return results


@router.get(
    "/{service}/oauth-config",
    response_model=OAuthProviderConfigResponse,
    summary="Inspect effective OAuth2 provider configuration for a service (MVP-09)",
)
async def get_service_oauth_config(
    service: str,
    _current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
) -> OAuthProviderConfigResponse:
    slug = _normalize_service_slug(service)
    row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()
    db_override = _extract_db_oauth_override(row)
    display_name = (
        row.display_name
        if row
        else (SERVICE_DEFINITIONS[slug].display_name if slug in SERVICE_DEFINITIONS else slug.capitalize())
    )
    return _build_provider_config_response(
        service=slug,
        display_name=display_name,
        settings=settings,
        db_override=db_override,
    )


@router.put(
    "/{service}/oauth-config",
    response_model=OAuthProviderConfigResponse,
    summary="Configure or override OAuth2 provider settings for a service (MVP-09)",
)
async def update_service_oauth_config(
    service: str,
    payload: OAuthProviderConfigUpdate,
    _current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
) -> OAuthProviderConfigResponse:
    slug = _normalize_service_slug(service)
    try:
        validated_authorize_url = validate_outbound_url(
            payload.authorize_url,
            context=f"oauth_config:{slug}:authorize_url",
        )
        validated_token_url = validate_outbound_url(
            payload.token_url,
            context=f"oauth_config:{slug}:token_url",
        )
    except SSRFBlockedError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()

    if row is None:
        default_name = SERVICE_DEFINITIONS[slug].display_name if slug in SERVICE_DEFINITIONS else slug.capitalize()
        row = Service(
            name=slug,
            display_name=(payload.display_name or default_name).strip(),
            auth_type="oauth2",
            is_enabled=True,
            service_metadata={},
        )
        db.add(row)
    elif payload.display_name and payload.display_name.strip():
        row.display_name = payload.display_name.strip()

    existing_meta = dict(row.service_metadata) if isinstance(row.service_metadata, dict) else {}
    existing_oauth = dict(existing_meta.get("oauth_config") or {})

    oauth_config: dict[str, Any] = {
        "authorize_url": validated_authorize_url,
        "token_url": validated_token_url,
        "scopes": [s.strip() for s in payload.scopes if s.strip()],
        "token_auth_method": payload.token_auth_method,
        "supports_refresh": payload.supports_refresh,
        "extra_authorize_params": {
            k.strip(): v.strip() for k, v in payload.extra_authorize_params.items() if k.strip()
        },
    }
    if payload.redirect_uri and payload.redirect_uri.strip():
        oauth_config["redirect_uri"] = payload.redirect_uri.strip()

    if payload.client_id is not None and payload.client_id.strip():
        oauth_config["client_id"] = payload.client_id.strip()
    elif "client_id" in existing_oauth:
        oauth_config["client_id"] = existing_oauth["client_id"]

    if payload.client_secret is not None and payload.client_secret.strip():
        try:
            encrypted = settings.get_cipher().encrypt(
                aad=f"service-oauth-secret:{slug}",
                plaintext=payload.client_secret.strip(),
            )
        except TokenCipherNotConfiguredError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="TOKEN_ENCRYPTION_KEY must be configured before saving OAuth2 client secrets.",
            ) from exc
        oauth_config["encrypted_client_secret"] = encrypted.ciphertext_b64
        oauth_config["client_secret_nonce"] = encrypted.nonce_b64
    elif existing_oauth.get("encrypted_client_secret") and existing_oauth.get("client_secret_nonce"):
        oauth_config["encrypted_client_secret"] = existing_oauth["encrypted_client_secret"]
        oauth_config["client_secret_nonce"] = existing_oauth["client_secret_nonce"]

    existing_meta["oauth_config"] = oauth_config
    row.service_metadata = existing_meta
    await db.commit()
    await db.refresh(row)

    return _build_provider_config_response(
        service=slug,
        display_name=row.display_name,
        settings=settings,
        db_override=oauth_config,
    )


@router.get(
    "/{service}/authorize",
    response_model=OAuthAuthorizeResponse,
    summary="Start OAuth2 / PKCE authorization for a service (MVP-09)",
)
async def authorize_service(
    service: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
    oauth_client: Annotated[ServiceOAuthClient, Depends(get_service_oauth_client)],
) -> OAuthAuthorizeResponse:
    slug = _normalize_service_slug(service)
    row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()
    db_override = _extract_db_oauth_override(row)

    state = create_service_oauth_state(
        user_id=current_user.id,
        service=slug,
        expire_minutes=settings.oauth_state_expire_minutes,
    )
    try:
        authorization_url = oauth_client.build_authorization_url(
            service=slug,
            state=state,
            settings=settings,
            db_override=db_override,
        )
    except UnsupportedOAuthServiceError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (ServiceOAuthNotConfiguredError, TokenCipherNotConfiguredError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return OAuthAuthorizeResponse(authorization_url=authorization_url, state=state)


@router.get(
    "/{service}/callback",
    response_model=MessageResponse,
    summary="Handle OAuth2 callback and store encrypted token (MVP-09)",
)
async def service_callback(
    service: str,
    code: str,
    state: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
    oauth_client: Annotated[ServiceOAuthClient, Depends(get_service_oauth_client)],
) -> MessageResponse:
    slug = _normalize_service_slug(service)
    try:
        decode_service_oauth_state(
            state=state,
            expected_service=slug,
            expected_user_id=current_user.id,
        )
    except ServiceOAuthStateError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()
    db_override = _extract_db_oauth_override(row)

    try:
        token_bundle = await oauth_client.exchange_code(
            service=slug,
            code=code,
            settings=settings,
            db_override=db_override,
        )
    except UnsupportedOAuthServiceError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (ServiceOAuthNotConfiguredError, TokenCipherNotConfiguredError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ServiceOAuthExchangeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    cipher = settings.get_cipher()
    aad = aad_for_user_token(current_user.id, slug)
    try:
        enc_access = cipher.encrypt(aad=aad, plaintext=token_bundle.access_token)
        enc_refresh = (
            encode_refresh_token(cipher, aad=aad, refresh_token=token_bundle.refresh_token)
            if token_bundle.refresh_token
            else None
        )
    except TokenCipherNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if row is None:
        default_def = SERVICE_DEFINITIONS.get(slug)
        row = Service(
            name=slug,
            display_name=default_def.display_name if default_def else slug.capitalize(),
            auth_type="oauth2",
            is_enabled=True,
            service_metadata={},
        )
        db.add(row)
        await db.flush()

    now = datetime.now(UTC)
    existing_tokens = list(
        (
            await db.execute(
                select(OAuthToken).where(
                    OAuthToken.user_id == current_user.id,
                    OAuthToken.service_id == row.id,
                    OAuthToken.revoked_at.is_(None),
                )
            )
        )
        .scalars()
        .all()
    )
    for prev in existing_tokens:
        prev.revoked_at = now
        prev.updated_at = now

    db.add(
        OAuthToken(
            user_id=current_user.id,
            service_id=row.id,
            encrypted_access_token=enc_access.ciphertext_b64,
            encrypted_refresh_token=enc_refresh,
            nonce_iv=enc_access.nonce_b64,
            scopes=" ".join(token_bundle.scopes) if token_bundle.scopes else None,
            expires_at=token_bundle.expires_at,
        )
    )
    await db.commit()
    return MessageResponse(message=f"Service '{slug}' connected successfully.")


@router.post(
    "/{service}/credentials",
    response_model=MessageResponse,
    summary="Save encrypted API key / bot credentials for a non-OAuth2 service (e.g. Discord)",
)
async def save_service_credentials(
    service: str,
    payload: ServiceCredentialsUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
) -> MessageResponse:
    slug = _normalize_service_slug(service)
    cleaned = {k.strip(): v.strip() for k, v in payload.credentials.items() if k.strip() and v.strip()}
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one non-empty credential value is required.",
        )

    row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()
    if row is None:
        default_def = SERVICE_DEFINITIONS.get(slug)
        row = Service(
            name=slug,
            display_name=default_def.display_name if default_def else slug.capitalize(),
            auth_type=default_def.auth_type if default_def else "api_key",
            is_enabled=True,
            service_metadata={},
        )
        db.add(row)
        await db.flush()

    cipher = settings.get_cipher()
    aad = aad_for_user_token(current_user.id, slug)
    try:
        enc = cipher.encrypt(aad=aad, plaintext=json.dumps(cleaned))
    except TokenCipherNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TOKEN_ENCRYPTION_KEY must be configured before saving credentials.",
        ) from exc

    now = datetime.now(UTC)
    existing_tokens = list(
        (
            await db.execute(
                select(OAuthToken).where(
                    OAuthToken.user_id == current_user.id,
                    OAuthToken.service_id == row.id,
                    OAuthToken.revoked_at.is_(None),
                )
            )
        )
        .scalars()
        .all()
    )
    for prev in existing_tokens:
        prev.revoked_at = now
        prev.updated_at = now

    db.add(
        OAuthToken(
            user_id=current_user.id,
            service_id=row.id,
            encrypted_access_token=enc.ciphertext_b64,
            encrypted_refresh_token=None,
            nonce_iv=enc.nonce_b64,
            scopes=" ".join(sorted(cleaned.keys())),
            expires_at=None,
        )
    )
    await db.commit()
    return MessageResponse(message=f"Credentials saved for service '{slug}'.")


@router.delete(
    "/{service}",
    response_model=MessageResponse,
    summary="Revoke and disconnect a service (MVP-09)",
)
async def disconnect_service(
    service: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    slug = _normalize_service_slug(service)
    row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()
    if row is None and slug not in SERVICE_DEFINITIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Service '{slug}' not found.")

    if row is not None:
        now = datetime.now(UTC)
        active_tokens = list(
            (
                await db.execute(
                    select(OAuthToken).where(
                        OAuthToken.user_id == current_user.id,
                        OAuthToken.service_id == row.id,
                        OAuthToken.revoked_at.is_(None),
                    )
                )
            )
            .scalars()
            .all()
        )
        for tok in active_tokens:
            tok.revoked_at = now
            tok.updated_at = now
        await db.commit()

    return MessageResponse(message=f"Service '{slug}' disconnected successfully.")
