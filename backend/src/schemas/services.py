from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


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


class ServiceCredentialsUpdate(BaseModel):
    """User-supplied API key / token credentials for non-OAuth2 services (e.g. Discord, Jenkins)."""

    credentials: dict[str, str] = Field(
        ...,
        examples=[{"webhook_url": "https://discord.com/api/webhooks/...", "bot_token": "..."}],
    )
