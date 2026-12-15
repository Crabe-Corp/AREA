import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from src.db.models.services import OAuthToken, Service
from src.db.session import get_session_factory
from src.engine.policies import UserCredentialRecord
from src.services.crypto import TokenCipher, TokenCipherError
from src.services.oauth_providers import (
    ServiceOAuthClient,
    ServiceOAuthError,
    ServiceOAuthSettings,
    get_service_oauth_client,
    get_service_oauth_settings,
)

_REFRESH_SKEW_SECONDS = 60


def aad_for_user_token(user_id: UUID, service_name: str) -> str:
    """Build deterministic AAD binding an encrypted OAuth token to (user_id, service)."""
    return f"{user_id}:{service_name}"


def encode_refresh_token(cipher: TokenCipher, *, aad: str, refresh_token: str) -> str:
    """Encrypt a refresh token with its own fresh 96-bit AES-GCM nonce."""
    enc = cipher.encrypt(aad=aad, plaintext=refresh_token)
    return f"{enc.nonce_b64}:{enc.ciphertext_b64}"


def decode_refresh_token(cipher: TokenCipher, *, aad: str, stored: str | None) -> str | None:
    """Decrypt a refresh token stored as `<nonce_b64>:<ciphertext_b64>`."""
    if not stored or ":" not in stored:
        return None
    nonce_b64, ciphertext_b64 = stored.split(":", 1)
    return cipher.decrypt(aad=aad, ciphertext_b64=ciphertext_b64, nonce_b64=nonce_b64)


def parse_stored_scopes(raw: str | None) -> list[str]:
    """Parse space/comma-separated scopes stored in `oauth_tokens.scopes`."""
    if not raw or not raw.strip():
        return []
    return [s.strip() for s in raw.replace(",", " ").split() if s.strip()]


def _needs_refresh(expires_at: datetime | None) -> bool:
    if expires_at is None:
        return False
    aware = expires_at if expires_at.tzinfo is not None else expires_at.replace(tzinfo=UTC)
    return aware <= datetime.now(UTC) + timedelta(seconds=_REFRESH_SKEW_SECONDS)


class PostgresCredentialProvider:
    """PostgreSQL-backed ICredentialProvider decrypting AES-256-GCM OAuth tokens (MVP-09 / SEC-CRYPTO)."""

    def __init__(
        self,
        *,
        session_factory: Callable[[], async_sessionmaker[AsyncSession]]
        | async_sessionmaker[AsyncSession]
        | None = None,
        settings: ServiceOAuthSettings | None = None,
        oauth_client: ServiceOAuthClient | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings
        self._oauth_client = oauth_client

    def _resolve_session_factory(self) -> async_sessionmaker[AsyncSession]:
        if self._session_factory is None:
            return get_session_factory()
        if isinstance(self._session_factory, async_sessionmaker):
            return self._session_factory
        return self._session_factory()

    async def get_credentials(
        self,
        user_id: UUID,
        service_name: str,
        *,
        credential_id: UUID | None = None,
    ) -> UserCredentialRecord | None:
        """Load, decrypt, and auto-refresh (when expired & supported) a user's service credentials."""
        svc_slug = service_name.strip().lower()
        cfg = self._settings or get_service_oauth_settings()
        cipher = cfg.get_cipher()
        aad = aad_for_user_token(user_id, svc_slug)

        session_factory = self._resolve_session_factory()
        async with session_factory() as session:
            filters = [
                OAuthToken.user_id == user_id,
                Service.name == svc_slug,
                OAuthToken.revoked_at.is_(None),
            ]
            if credential_id is not None:
                filters.append(OAuthToken.id == credential_id)
            stmt = (
                select(OAuthToken)
                .join(Service, OAuthToken.service_id == Service.id)
                .options(selectinload(OAuthToken.service))
                .where(*filters)
                .order_by(OAuthToken.updated_at.desc())
                .limit(1)
            )
            token_row = (await session.execute(stmt)).scalar_one_or_none()
            if token_row is None:
                return None

            try:
                access_token = cipher.decrypt(
                    aad=aad,
                    ciphertext_b64=token_row.encrypted_access_token,
                    nonce_b64=token_row.nonce_iv,
                )
            except TokenCipherError:
                return None

            scopes = parse_stored_scopes(token_row.scopes)
            expires_at = token_row.expires_at

            if _needs_refresh(expires_at) and token_row.encrypted_refresh_token:
                try:
                    refresh_token = decode_refresh_token(
                        cipher,
                        aad=aad,
                        stored=token_row.encrypted_refresh_token,
                    )
                    if refresh_token:
                        db_override: dict[str, Any] | None = None
                        if token_row.service and isinstance(token_row.service.service_metadata, dict):
                            raw_override = token_row.service.service_metadata.get("oauth_config")
                            if isinstance(raw_override, dict):
                                db_override = raw_override

                        client = self._oauth_client or get_service_oauth_client()
                        refreshed = await client.refresh_access_token(
                            service=svc_slug,
                            refresh_token=refresh_token,
                            settings=cfg,
                            db_override=db_override,
                        )
                        enc_access = cipher.encrypt(aad=aad, plaintext=refreshed.access_token)
                        token_row.encrypted_access_token = enc_access.ciphertext_b64
                        token_row.nonce_iv = enc_access.nonce_b64
                        if refreshed.refresh_token:
                            token_row.encrypted_refresh_token = encode_refresh_token(
                                cipher,
                                aad=aad,
                                refresh_token=refreshed.refresh_token,
                            )
                        token_row.scopes = " ".join(refreshed.scopes) if refreshed.scopes else token_row.scopes
                        token_row.expires_at = refreshed.expires_at
                        token_row.updated_at = datetime.now(UTC)
                        await session.commit()

                        access_token = refreshed.access_token
                        scopes = refreshed.scopes or scopes
                        expires_at = refreshed.expires_at
                except (ServiceOAuthError, TokenCipherError):
                    # Keep returning the stored record with its expired timestamp so
                    # preflight/runner reports AUTH_EXPIRED cleanly.
                    pass

            if token_row.service and token_row.service.auth_type == "api_key":
                try:
                    parsed = json.loads(access_token)
                except ValueError:
                    return None
                if not isinstance(parsed, dict):
                    return None
                cred_map = {str(k): SecretStr(str(v)) for k, v in parsed.items() if isinstance(v, str) and v.strip()}
                return UserCredentialRecord(
                    service=svc_slug,
                    credentials=cred_map,
                    scopes=scopes,
                    expires_at=expires_at,
                    revoked_at=token_row.revoked_at,
                )

            return UserCredentialRecord(
                service=svc_slug,
                credentials={"access_token": SecretStr(access_token)},
                scopes=scopes,
                expires_at=expires_at,
                revoked_at=token_row.revoked_at,
            )
