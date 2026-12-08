from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

HookTriggerType = Literal["poll", "webhook"]


class HookResponse(BaseModel):
    """Public inspection view of a workflow's autonomous trigger hook (never exposes secrets)."""

    id: UUID
    area_id: UUID
    service: str
    action: str
    trigger_type: HookTriggerType
    supported_trigger_types: list[HookTriggerType] = Field(default_factory=list)
    poll_interval_sec: int
    enabled: bool
    last_cursor: str | None = None
    last_polled_at: datetime | None = None
    next_poll_at: datetime | None = None
    consecutive_errors: int = 0
    last_error_code: str | None = None
    has_webhook_secret: bool = False
    webhook_url: str | None = None
    created_at: datetime


class HookUpdateRequest(BaseModel):
    """Partial configuration update for a workflow trigger hook."""

    trigger_type: HookTriggerType | None = None
    poll_interval_sec: int | None = Field(default=None, ge=10, le=86_400)
    enabled: bool | None = None


class WebhookSecretRotateResponse(BaseModel):
    """One-time response containing a newly generated webhook secret for external registration."""

    hook_id: UUID
    area_id: UUID
    webhook_url: str
    webhook_secret: str
    rotated_at: datetime


class HookPollNowResponse(BaseModel):
    """Immediate summary returned after manually triggering one hook poll cycle."""

    hook_id: UUID
    status: Literal["ok", "skipped_locked", "skipped_inactive", "error"]
    events_fetched: int = 0
    events_dispatched: int = 0
    events_deduplicated: int = 0
    next_cursor: str | None = None
    execution_log_ids: list[int] = Field(default_factory=list)
    error_code: str | None = None
    next_poll_at: datetime | None = None


class WebhookAckResponse(BaseModel):
    """Acknowledgement returned to an external webhook provider (e.g. GitHub)."""

    status: Literal["dispatched", "duplicate", "ignored", "pong"]
    hook_id: UUID
    event_id: str | None = None
    execution_log_id: int | None = None
    detail: str | None = None
