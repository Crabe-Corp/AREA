from datetime import datetime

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
