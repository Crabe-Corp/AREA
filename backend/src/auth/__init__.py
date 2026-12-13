from src.auth.config import AuthSettings, get_auth_settings
from src.auth.dependencies import get_current_user
from src.auth.email import EmailSender, get_email_sender
from src.auth.oidc import (
    GoogleOidcClient,
    OidcConfigurationError,
    OidcExchangeError,
    OidcUserInfo,
    get_google_oidc_client,
)
from src.auth.repository import AuthRepository, get_auth_repository
from src.auth.security import (
    AccessTokenPayload,
    InvalidAccessTokenError,
    create_access_token,
    create_oidc_state_token,
    decode_access_token,
    decode_oidc_state_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    verify_password,
)

__all__ = [
    "AccessTokenPayload",
    "AuthRepository",
    "AuthSettings",
    "EmailSender",
    "GoogleOidcClient",
    "InvalidAccessTokenError",
    "OidcConfigurationError",
    "OidcExchangeError",
    "OidcUserInfo",
    "create_access_token",
    "create_oidc_state_token",
    "decode_access_token",
    "decode_oidc_state_token",
    "generate_opaque_token",
    "get_auth_repository",
    "get_auth_settings",
    "get_current_user",
    "get_email_sender",
    "get_google_oidc_client",
    "hash_password",
    "hash_token",
    "password_needs_rehash",
    "verify_password",
]
