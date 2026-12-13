from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth.repository import AuthRepository, get_auth_repository
from src.auth.security import InvalidAccessTokenError, decode_access_token
from src.db.models.auth import User

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Could not validate credentials.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    repo: Annotated[AuthRepository, Depends(get_auth_repository)],
) -> User:
    """FastAPI dependency returning the authenticated, active User for a Bearer JWT."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Missing bearer token.")

    try:
        payload = decode_access_token(credentials.credentials)
    except InvalidAccessTokenError as exc:
        raise _unauthorized("Invalid or expired access token.") from exc

    user = await repo.get_user_by_id(payload.user_id)
    if user is None or not user.is_active:
        raise _unauthorized("User account is inactive or does not exist.")

    return user
