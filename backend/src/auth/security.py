import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from src.auth.config import AuthSettings, get_auth_settings

_password_hasher = PasswordHasher()


class InvalidAccessTokenError(Exception):
    """Raised when a JWT access token is missing claims, malformed, expired, or invalid."""


@dataclass(frozen=True)
class AccessTokenPayload:
    """Validated claims extracted from a JWT access token."""

    user_id: UUID
    role: str
    issued_at: datetime
    expires_at: datetime


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """Return True if the stored Argon2 hash uses outdated parameters."""
    return _password_hasher.check_needs_rehash(password_hash)


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    """Return the hex-encoded SHA-256 hash of an opaque token for safe DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    user_id: UUID,
    role: str,
    settings: AuthSettings | None = None,
) -> str:
    """Create a signed short-lived JWT access token for the given user."""
    cfg = settings or get_auth_settings()
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=cfg.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": now,
        "exp": expires_at,
    }
    return jwt.encode(payload, cfg.jwt_secret, algorithm=cfg.jwt_algorithm)


def decode_access_token(
    token: str,
    settings: AuthSettings | None = None,
) -> AccessTokenPayload:
    """Verify a JWT access token and return its validated claims."""
    cfg = settings or get_auth_settings()
    try:
        raw_payload = jwt.decode(
            token,
            cfg.jwt_secret,
            algorithms=[cfg.jwt_algorithm],
            options={"require": ["sub", "role", "type", "iat", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise InvalidAccessTokenError("Invalid or expired access token.") from exc

    if raw_payload.get("type") != "access":
        raise InvalidAccessTokenError("Unexpected token type.")

    try:
        user_id = UUID(str(raw_payload["sub"]))
        issued_at = datetime.fromtimestamp(float(raw_payload["iat"]), tz=UTC)
        expires_at = datetime.fromtimestamp(float(raw_payload["exp"]), tz=UTC)
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidAccessTokenError("Malformed access token claims.") from exc

    role = raw_payload.get("role")
    if not isinstance(role, str) or not role:
        raise InvalidAccessTokenError("Missing role claim in access token.")

    return AccessTokenPayload(
        user_id=user_id,
        role=role,
        issued_at=issued_at,
        expires_at=expires_at,
    )


def create_oidc_state_token(
    provider: str,
    settings: AuthSettings | None = None,
    *,
    code_challenge: str | None = None,
    redirect_uri: str | None = None,
) -> str:
    """Create a short-lived signed OIDC state token to protect against CSRF and bind PKCE."""
    cfg = settings or get_auth_settings()
    now = datetime.now(UTC)
    payload: dict[str, object] = {
        "type": "oidc_state",
        "provider": provider,
        "nonce": secrets.token_urlsafe(16),
        "iat": now,
        "exp": now + timedelta(minutes=cfg.oidc_state_expire_minutes),
    }
    if code_challenge:
        payload["code_challenge"] = code_challenge
    if redirect_uri:
        payload["redirect_uri"] = redirect_uri
    return jwt.encode(payload, cfg.jwt_secret, algorithm=cfg.jwt_algorithm)


def decode_oidc_state_token(
    state: str,
    expected_provider: str,
    settings: AuthSettings | None = None,
) -> dict[str, object]:
    """Verify a signed OIDC state token and return its validated claims."""
    cfg = settings or get_auth_settings()
    try:
        raw_payload = jwt.decode(
            state,
            cfg.jwt_secret,
            algorithms=[cfg.jwt_algorithm],
            options={"require": ["type", "provider", "nonce", "iat", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise InvalidAccessTokenError("Invalid or expired OIDC state.") from exc

    if raw_payload.get("type") != "oidc_state" or raw_payload.get("provider") != expected_provider:
        raise InvalidAccessTokenError("OIDC state provider mismatch.")
    return raw_payload
