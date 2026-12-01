from typing import Any

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Standard API error payload."""

    code: str = Field(..., examples=["VALIDATION_ERROR"])
    message: str = Field(..., examples=["Invalid request parameters"])
    details: dict[str, Any] | None = Field(default=None)


class MessageResponse(BaseModel):
    """Generic status message response."""

    message: str = Field(..., examples=["Operation completed successfully"])


class HealthResponse(BaseModel):
    """Service health check response (SYS-HEALTH)."""

    status: str = Field(..., examples=["ok"])
    version: str = Field(..., examples=["0.2.0"])
    checks: dict[str, str] = Field(
        default_factory=dict,
        examples=[{"api": "ok", "database": "pending", "redis": "pending"}],
    )
