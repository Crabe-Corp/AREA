from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Local user registration payload (MVP-07)."""

    name: str = Field(..., min_length=2, max_length=60, examples=["Lucas"])
    email: EmailStr = Field(..., examples=["lucas@epitech.eu"])
    password: str = Field(..., min_length=8, max_length=128)
    locale: str = Field(default="fr", pattern="^(fr|en)$")


class VerifyEmailRequest(BaseModel):
    """Email verification token payload (MVP-07)."""

    token: str = Field(..., min_length=16)


class ResendVerificationRequest(BaseModel):
    """Request a new email verification link (MVP-07)."""

    email: EmailStr = Field(..., examples=["lucas@epitech.eu"])


class LoginRequest(BaseModel):
    """Local user login payload (MVP-07)."""

    email: EmailStr = Field(..., examples=["lucas@epitech.eu"])
    password: str = Field(..., min_length=1)


class RefreshRequest(BaseModel):
    """Access token refresh payload."""

    refresh_token: str = Field(..., min_length=16)


class LogoutRequest(BaseModel):
    """Session revocation payload (MVP-07)."""

    refresh_token: str = Field(..., min_length=16)


class TokenResponse(BaseModel):
    """JWT access + refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., examples=[900])


class UserProfileResponse(BaseModel):
    """Authenticated user profile."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: EmailStr
    role: str = Field(..., examples=["user"])
    locale: str = Field(..., examples=["fr"])
    is_verified: bool
    created_at: datetime


class GdprDataInventoryItem(BaseModel):
    """GDPR Article 15/30 personal data category descriptor (SEC-GDPR)."""

    category: str
    table: str
    purpose: str
    legal_basis: str
    retention: str
    excluded_secrets: list[str] = Field(default_factory=list)


class GdprExportResponse(BaseModel):
    """Full machine-readable GDPR data export for the authenticated user (SEC-GDPR)."""

    model_config = ConfigDict(populate_by_name=True)

    schema_version: str = Field(default="solar.gdpr-portability.v1", alias="schema")
    exported_at: datetime
    legal_basis: str = "GDPR Art. 15 (Right of access) & Art. 20 (Right to data portability)"
    data_inventory: list[GdprDataInventoryItem]
    profile: UserProfileResponse
    oidc_accounts: list[dict[str, Any]]
    sessions: list[dict[str, Any]]
    service_connections: list[dict[str, Any]]
    workflows: list[dict[str, Any]]
    execution_logs: list[dict[str, Any]]
