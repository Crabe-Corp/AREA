import ipaddress
from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


def _validate_public_https_url(raw_url: str) -> str:
    """Reject non-HTTPS, local, single-label (Docker internal), or non-global IP URLs (anti-SSRF)."""
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme != "https":
        raise ValueError("OAuth2 provider URLs must use https://.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("OAuth2 provider URLs must not contain credentials.")
    if parsed.port is not None and parsed.port != 443:
        raise ValueError("OAuth2 provider URLs must not specify a non-standard port.")

    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if (
        not host
        or host in {"localhost", "localhost.localdomain"}
        or host.endswith((".local", ".internal", ".localhost"))
    ):
        raise ValueError("OAuth2 provider URL host must be a public domain.")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if "." not in host:
            raise ValueError("OAuth2 provider URL host must be a public fully-qualified domain.") from None
    else:
        if not ip.is_global:
            raise ValueError("OAuth2 provider URL must not target private or loopback IP addresses.")

    return cleaned


class ServiceConnectionStatus(BaseModel):
    """User's OAuth2 / API connection status for a given service (MVP-09)."""

    service: str = Field(..., examples=["github"])
    display_name: str = Field(..., examples=["GitHub"])
    auth_type: str = Field(..., examples=["oauth2"])
    connected: bool
    scopes: list[str] = Field(default_factory=list)
    expires_at: datetime | None = None


class OAuthAuthorizeResponse(BaseModel):
    """Authorization URL returned to start OAuth2 / PKCE flow."""

    authorization_url: str = Field(
        ...,
        examples=["https://github.com/login/oauth/authorize?client_id=..."],
    )
    state: str


class OAuthProviderConfigResponse(BaseModel):
    """Non-secret OAuth2 provider configuration for a service (file + env + DB override)."""

    service: str = Field(..., examples=["github"])
    display_name: str = Field(..., examples=["GitHub"])
    authorize_url: str = ""
    token_url: str = ""
    redirect_uri: str = ""
    scopes: list[str] = Field(default_factory=list)
    token_auth_method: Literal["body", "basic_json"] = "body"
    supports_refresh: bool = False
    extra_authorize_params: dict[str, str] = Field(default_factory=dict)
    client_id: str = ""
    has_client_secret: bool = False
    configured: bool = False
    source: Literal["db", "env", "file", "none"] = "none"


class OAuthProviderConfigUpdate(BaseModel):
    """Payload to create or update a service's OAuth2 provider configuration from the UI."""

    display_name: str | None = Field(default=None, max_length=120)
    authorize_url: str = Field(..., min_length=8, max_length=512)
    token_url: str = Field(..., min_length=8, max_length=512)
    redirect_uri: str | None = Field(default=None, max_length=512)
    scopes: list[str] = Field(default_factory=list)
    token_auth_method: Literal["body", "basic_json"] = "body"
    supports_refresh: bool = False
    extra_authorize_params: dict[str, str] = Field(default_factory=dict)
    client_id: str | None = Field(default=None, max_length=256)
    client_secret: str | None = Field(default=None, max_length=512)

    @field_validator("authorize_url", "token_url")
    @classmethod
    def validate_provider_urls(cls, value: str) -> str:
        return _validate_public_https_url(value)


class ServiceCredentialsUpdate(BaseModel):
    """User-supplied API key / token credentials for non-OAuth2 services (e.g. Discord, Jenkins)."""

    credentials: dict[str, str] = Field(
        ...,
        examples=[{"webhook_url": "https://discord.com/api/webhooks/...", "bot_token": "..."}],
    )
