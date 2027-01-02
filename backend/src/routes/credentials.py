import json
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.ai.errors import AINodeError
from src.ai.models import list_provider_models
from src.auth.dependencies import get_current_user
from src.clients.connectors import ConnectorClient, ConnectorClientError, get_connector_client
from src.db.models.auth import User
from src.db.models.services import OAuthToken, Service
from src.db.session import get_db
from src.engine.catalog import SERVICE_DEFINITIONS
from src.schemas.common import MessageResponse
from src.schemas.credentials import (
    AIModelItem,
    AIModelListRequest,
    AIModelListResponse,
    CredentialCreateRequest,
    CredentialListResponse,
    CredentialSummary,
    CredentialTestResponse,
    CredentialUpdateRequest,
)
from src.services.credentials import aad_for_user_token, parse_stored_scopes
from src.services.crypto import TokenCipherError, TokenCipherNotConfiguredError
from src.services.oauth_providers import ServiceOAuthSettings, get_service_oauth_settings

router = APIRouter(prefix="/api/v1/credentials", tags=["Credentials"])

_SAFE_METADATA_KEYS = frozenset({"provider", "model", "username", "base_url"})


def extract_safe_metadata(cleaned: dict[str, str]) -> dict[str, Any]:
    """Keep only non-sensitive display hints for the UI vault (never stores secrets)."""
    return {k: v for k, v in cleaned.items() if k in _SAFE_METADATA_KEYS and v}


def _to_summary(row: OAuthToken) -> CredentialSummary:
    svc = row.service
    return CredentialSummary(
        id=row.id,
        service=svc.name if svc else "unknown",
        display_name=svc.display_name if svc else "Unknown",
        auth_type=svc.auth_type if svc else "api_key",
        label=row.label or "Default",
        scopes=parse_stored_scopes(row.scopes),
        metadata=dict(row.credential_metadata) if isinstance(row.credential_metadata, dict) else {},
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get("", response_model=CredentialListResponse, summary="List named credentials for current user")
async def list_credentials(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[str | None, Query(max_length=64)] = None,
) -> CredentialListResponse:
    stmt = (
        select(OAuthToken)
        .join(Service, OAuthToken.service_id == Service.id)
        .options(selectinload(OAuthToken.service))
        .where(OAuthToken.user_id == current_user.id, OAuthToken.revoked_at.is_(None))
        .order_by(OAuthToken.updated_at.desc())
    )
    if service and service.strip():
        stmt = stmt.where(Service.name == service.strip().lower())
    rows = list((await db.execute(stmt)).scalars().all())
    return CredentialListResponse(credentials=[_to_summary(r) for r in rows])


@router.post(
    "",
    response_model=CredentialSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new named encrypted credential profile",
)
async def create_credential(
    payload: CredentialCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
) -> CredentialSummary:
    slug = payload.service.strip().lower()
    cleaned = {k.strip(): v.strip() for k, v in payload.credentials.items() if k.strip() and v.strip()}
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one non-empty credential field is required.",
        )

    svc_row = (await db.execute(select(Service).where(Service.name == slug))).scalar_one_or_none()
    if svc_row is None:
        default_def = SERVICE_DEFINITIONS.get(slug)
        svc_row = Service(
            name=slug,
            display_name=default_def.display_name if default_def else slug.capitalize(),
            auth_type=default_def.auth_type if default_def else "api_key",
            is_enabled=True,
            service_metadata={},
        )
        db.add(svc_row)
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

    token_row = OAuthToken(
        user_id=current_user.id,
        service_id=svc_row.id,
        label=payload.label.strip(),
        credential_metadata=extract_safe_metadata(cleaned),
        encrypted_access_token=enc.ciphertext_b64,
        encrypted_refresh_token=None,
        nonce_iv=enc.nonce_b64,
        scopes=" ".join(sorted(cleaned.keys())),
        expires_at=None,
    )
    db.add(token_row)
    await db.commit()
    await db.refresh(token_row)
    token_row.service = svc_row
    return _to_summary(token_row)


@router.patch(
    "/{credential_id}",
    response_model=CredentialSummary,
    summary="Rename or rotate a named credential profile",
)
async def update_credential(
    credential_id: UUID,
    payload: CredentialUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
) -> CredentialSummary:
    stmt = (
        select(OAuthToken)
        .options(selectinload(OAuthToken.service))
        .where(
            OAuthToken.id == credential_id,
            OAuthToken.user_id == current_user.id,
            OAuthToken.revoked_at.is_(None),
        )
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found.")

    if payload.label is not None and payload.label.strip():
        row.label = payload.label.strip()

    if payload.credentials is not None:
        cleaned = {k.strip(): v.strip() for k, v in payload.credentials.items() if k.strip() and v.strip()}
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="At least one non-empty credential field is required.",
            )
        slug = row.service.name if row.service else "unknown"
        cipher = settings.get_cipher()
        aad = aad_for_user_token(current_user.id, slug)
        try:
            enc = cipher.encrypt(aad=aad, plaintext=json.dumps(cleaned))
        except TokenCipherNotConfiguredError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="TOKEN_ENCRYPTION_KEY must be configured before saving credentials.",
            ) from exc
        row.encrypted_access_token = enc.ciphertext_b64
        row.nonce_iv = enc.nonce_b64
        row.scopes = " ".join(sorted(cleaned.keys()))
        row.credential_metadata = extract_safe_metadata(cleaned)

    row.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(row)
    return _to_summary(row)


@router.delete(
    "/{credential_id}",
    response_model=MessageResponse,
    summary="Revoke and delete a named credential profile",
)
async def delete_credential(
    credential_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    stmt = select(OAuthToken).where(
        OAuthToken.id == credential_id,
        OAuthToken.user_id == current_user.id,
        OAuthToken.revoked_at.is_(None),
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found.")
    now = datetime.now(UTC)
    row.revoked_at = now
    row.updated_at = now
    await db.commit()
    return MessageResponse(message=f"Credential '{row.label}' revoked.")


@router.post(
    "/{credential_id}/test",
    response_model=CredentialTestResponse,
    summary="Test a stored credential against its target connector",
)
async def test_credential(
    credential_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
    connectors: Annotated[ConnectorClient, Depends(get_connector_client)],
) -> CredentialTestResponse:
    stmt = (
        select(OAuthToken)
        .options(selectinload(OAuthToken.service))
        .where(
            OAuthToken.id == credential_id,
            OAuthToken.user_id == current_user.id,
            OAuthToken.revoked_at.is_(None),
        )
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found.")

    slug = row.service.name if row.service else "unknown"
    cipher = settings.get_cipher()
    aad = aad_for_user_token(current_user.id, slug)
    try:
        raw = cipher.decrypt(aad=aad, ciphertext_b64=row.encrypted_access_token, nonce_b64=row.nonce_iv)
    except TokenCipherError:
        return CredentialTestResponse(valid=False, detail="Impossible de déchiffrer ce credential.")

    if row.service and row.service.auth_type == "api_key":
        try:
            creds = json.loads(raw)
        except ValueError:
            return CredentialTestResponse(valid=False, detail="Format de credential invalide.")
    else:
        creds = {"access_token": raw}

    try:
        await connectors.verify_credentials(slug, creds)
        return CredentialTestResponse(valid=True, detail=f"Connexion validée pour '{row.label}' ({slug}).")
    except ConnectorClientError as exc:
        if exc.status_code == 404:
            return CredentialTestResponse(valid=True, detail=f"Credential '{row.label}' prêt (connecteur interne).")
        return CredentialTestResponse(valid=False, detail=f"Échec de vérification ({exc.status_code}) : {exc.detail}")
    except (httpx.HTTPError, OSError, ValueError) as exc:
        return CredentialTestResponse(valid=False, detail=f"Impossible de joindre le connecteur : {exc}")


@router.post(
    "/ai/models",
    response_model=AIModelListResponse,
    summary="Fetch live available models from an AI provider using a draft API key",
)
async def fetch_ai_models_live(
    payload: AIModelListRequest,
    current_user: Annotated[User, Depends(get_current_user)],
) -> AIModelListResponse:
    del current_user
    try:
        items = await list_provider_models(
            provider=payload.provider,
            api_key=payload.api_key,
            base_url=payload.base_url,
        )
    except AINodeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except (httpx.HTTPError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to query provider models: {exc}",
        ) from exc
    return AIModelListResponse(
        provider=payload.provider.strip().lower(),
        models=[AIModelItem(**item) for item in items],
    )


@router.get(
    "/{credential_id}/models",
    response_model=AIModelListResponse,
    summary="Fetch live available models for a saved encrypted AI credential",
)
async def fetch_ai_models_for_credential(
    credential_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[ServiceOAuthSettings, Depends(get_service_oauth_settings)],
) -> AIModelListResponse:
    stmt = (
        select(OAuthToken)
        .options(selectinload(OAuthToken.service))
        .where(
            OAuthToken.id == credential_id,
            OAuthToken.user_id == current_user.id,
            OAuthToken.revoked_at.is_(None),
        )
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None or not row.service or row.service.name != "ai":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI credential not found.")

    cipher = settings.get_cipher()
    aad = aad_for_user_token(current_user.id, "ai")
    try:
        raw = cipher.decrypt(aad=aad, ciphertext_b64=row.encrypted_access_token, nonce_b64=row.nonce_iv)
        creds = json.loads(raw)
    except (TokenCipherError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Stored AI credential could not be read.",
        ) from exc

    provider = str(creds.get("provider") or "openai").strip().lower()
    api_key = str(creds.get("api_key") or creds.get("api_token") or "").strip()
    base_url = str(creds.get("base_url") or "").strip() or None
    try:
        items = await list_provider_models(provider=provider, api_key=api_key, base_url=base_url)
    except AINodeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except (httpx.HTTPError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to query provider models: {exc}",
        ) from exc
    return AIModelListResponse(provider=provider, models=[AIModelItem(**item) for item in items])
