from typing import Annotated
from uuid import UUID

from fastapi import Header, HTTPException, status

from src.auth.security import InvalidAccessTokenError, decode_access_token
from src.engine.policies import ICredentialProvider, UserCredentialRecord
from src.services.credentials import PostgresCredentialProvider

DEFAULT_DEV_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


async def get_current_user_id(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> UUID:
    """Resolve active user UUID from Bearer JWT first, falling back to X-User-Id / dev UUID."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        try:
            return decode_access_token(token).user_id
        except InvalidAccessTokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    if x_user_id is None:
        return DEFAULT_DEV_USER_ID
    try:
        return UUID(x_user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid X-User-Id header: expected a valid UUID.",
        ) from exc


class InMemoryCredentialProvider:
    """In-memory implementation of ICredentialProvider for dev and automated tests.

    Drop-in replacement point for MVP-09 AES-256-GCM PostgreSQL credential storage:
    replace `get_credential_provider()` to return a Postgres-backed provider once
    OAuthToken encryption/decryption lands.
    """

    def __init__(self) -> None:
        self._store: dict[tuple[UUID, str], UserCredentialRecord] = {}

    async def get_credentials(
        self,
        user_id: UUID,
        service_name: str,
    ) -> UserCredentialRecord | None:
        """Return active user credentials for a service, or None if not connected."""
        return self._store.get((user_id, service_name))

    def set_credentials(self, user_id: UUID, record: UserCredentialRecord) -> None:
        """Store or overwrite credentials for a (user_id, service) pair."""
        self._store[(user_id, record.service)] = record

    def remove_credentials(self, user_id: UUID, service_name: str) -> None:
        """Remove stored credentials for a (user_id, service) pair if present."""
        self._store.pop((user_id, service_name), None)

    def clear(self) -> None:
        """Clear all in-memory credentials."""
        self._store.clear()


_default_credential_provider = PostgresCredentialProvider()


def get_credential_provider() -> ICredentialProvider:
    """FastAPI & worker dependency returning the active PostgreSQL-backed ICredentialProvider."""
    return _default_credential_provider
