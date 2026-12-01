from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class TriggerSpec(BaseModel):
    """Workflow trigger node (1 per AREA)."""

    service: str = Field(..., examples=["github"])
    action: str = Field(..., examples=["new_issue"])
    config: dict[str, Any] = Field(default_factory=dict)


class ConditionSpec(BaseModel):
    """Workflow IF/ELSE condition node (MVP-04)."""

    field: str = Field(..., examples=["trigger.label"])
    operator: Literal["eq", "neq", "contains", "gt", "lt", "exists"] = "eq"
    value: Any = Field(default=None, examples=["bug"])


class ReactionSpec(BaseModel):
    """Workflow reaction node (supports {{ scope.key }} interpolation)."""

    service: str = Field(..., examples=["discord"])
    reaction: str = Field(..., examples=["send_message"])
    config: dict[str, Any] = Field(
        default_factory=dict,
        examples=[{"channel_id": "123456", "content": "New issue: {{ trigger.title }}"}],
    )


class WorkflowCreateRequest(BaseModel):
    """Create a new AREA workflow (1 Trigger + optional Condition + >=1 Reaction)."""

    name: str = Field(..., min_length=1, max_length=120, examples=["GitHub Issue -> Discord"])
    description: str = Field(default="", max_length=500)
    enabled: bool = True
    trigger: TriggerSpec
    condition: ConditionSpec | None = None
    reactions: list[ReactionSpec] = Field(..., min_length=1)


class WorkflowUpdateRequest(BaseModel):
    """Partial update for an existing AREA workflow."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    enabled: bool | None = None
    trigger: TriggerSpec | None = None
    condition: ConditionSpec | None = None
    reactions: list[ReactionSpec] | None = Field(default=None, min_length=1)


class WorkflowResponse(BaseModel):
    """Persisted AREA workflow."""

    id: UUID
    user_id: UUID
    name: str
    description: str
    enabled: bool
    trigger: TriggerSpec
    condition: ConditionSpec | None = None
    reactions: list[ReactionSpec]
    created_at: datetime
    updated_at: datetime


class ExecutionLogResponse(BaseModel):
    """Single workflow execution log entry (MVP-04 / MVP-17)."""

    id: int
    area_id: UUID
    status: Literal["pending", "running", "success", "failed", "skipped"]
    steps_count: int
    trigger_payload: dict[str, Any] = Field(default_factory=dict)
    step_results: list[dict[str, Any]] = Field(default_factory=list)
    error_message: str | None = None
    duration_ms: int | None = None
    executed_at: datetime
