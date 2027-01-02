from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class CredentialSummary(BaseModel):
    """Non-sensitive summary of a stored user credential profile (n8n-style vault)."""

    id: UUID
    service: str
    display_name: str
    auth_type: str
    label: str
    scopes: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class CredentialListResponse(BaseModel):
    """List of active named credentials belonging to the current user."""

    credentials: list[CredentialSummary]


class CredentialCreateRequest(BaseModel):
    """Create a new named encrypted credential profile for a service."""

    service: str = Field(..., min_length=1, max_length=64, examples=["ai", "jenkins", "discord"])
    label: str = Field(..., min_length=1, max_length=80, examples=["Gemini Perso", "Jenkins Prod"])
    credentials: dict[str, str] = Field(
        ...,
        examples=[{"provider": "gemini", "api_key": "AIza...", "model": "gemini-2.5-flash"}],
    )


class CredentialUpdateRequest(BaseModel):
    """Rename a credential profile and/or rotate its encrypted secret payload."""

    label: str | None = Field(default=None, min_length=1, max_length=80)
    credentials: dict[str, str] | None = None


class CredentialTestResponse(BaseModel):
    """Result of testing a stored credential against its connector."""

    valid: bool
    detail: str


class AIModelItem(BaseModel):
    """Single model identifier returned live from a user's LLM provider."""

    id: str
    display_name: str


class AIModelListRequest(BaseModel):
    """Parameters to query available models live using an unsaved AI API key."""

    provider: str = Field(..., min_length=1, max_length=64, examples=["gemini"])
    api_key: str = Field(..., min_length=1, max_length=512)
    base_url: str | None = Field(default=None, max_length=512)


class AIModelListResponse(BaseModel):
    """Live model list fetched directly from the user's LLM provider."""

    provider: str
    models: list[AIModelItem]
