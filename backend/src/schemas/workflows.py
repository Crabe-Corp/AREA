from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

ErrorCode = Literal[
    "INVALID_STRUCTURE",
    "UNKNOWN_SERVICE",
    "UNKNOWN_ACTION",
    "UNKNOWN_REACTION",
    "MISSING_REQUIRED_PARAM",
    "INVALID_PARAM_FORMAT",
    "UNKNOWN_PLACEHOLDER_KEY",
    "FORBIDDEN_EXPRESSION",
    "POTENTIAL_LOOP_WARNING",
    "SERVICE_UNAVAILABLE",
    "CREDENTIAL_MISSING",
    "CREDENTIAL_EXPIRED",
    "CREDENTIAL_REVOKED",
    "CREDENTIAL_INVALID",
    "INSUFFICIENT_SCOPES",
    "STEP_TIMEOUT",
    "RUN_TIMEOUT",
    "UPSTREAM_RATE_LIMITED",
    "UPSTREAM_FORBIDDEN",
    "UPSTREAM_NOT_FOUND",
    "UPSTREAM_ERROR",
    "INTERPOLATION_ERROR",
    "CONDITION_ERROR",
    "INTERNAL_ERROR",
]

ActionHint = Literal["fix_config", "connect_service", "reconnect_service", "retry_later"]

ConditionOperator = Literal[
    "eq",
    "neq",
    "contains",
    "not_contains",
    "gt",
    "lt",
    "exists",
    "is_empty",
]

RunStatus = Literal["pending", "running", "success", "failed", "skipped", "deferred"]
StepStatus = Literal["success", "failed", "skipped", "deferred"]


class TriggerSpec(BaseModel):
    """Workflow trigger node (1 per AREA)."""

    service: str = Field(..., examples=["github"])
    action: str = Field(..., examples=["pull_request_opened"])
    config: dict[str, Any] = Field(default_factory=dict)
    credential_id: UUID | None = Field(default=None, description="Optional named credential profile ID.")
    trigger_type: Literal["poll", "webhook"] | None = Field(default=None, examples=["poll"])
    poll_interval_sec: int | None = Field(default=None, ge=10, le=86_400, examples=[60])


class ReactionSpec(BaseModel):
    """Workflow reaction node supporting {{ trigger.* }} and {{ node_id.* }} interpolation."""

    id: str | None = Field(default=None, max_length=64, examples=["step_1"])
    service: str = Field(..., examples=["discord"])
    reaction: str = Field(..., examples=["send_message"])
    config: dict[str, Any] = Field(
        default_factory=dict,
        examples=[{"channel_id": "123456789012345678", "content": "New PR: {{ trigger.title }}"}],
    )
    credential_id: UUID | None = Field(default=None, description="Optional named credential profile ID.")
    on_error: Literal["stop", "continue"] = "stop"
    timeout_sec: float = Field(default=10.0, ge=1.0, le=60.0)
    max_retries: int = Field(default=2, ge=0, le=5)


class ConditionSpec(BaseModel):
    """Workflow IF/ELSE condition node (max 1 non-nested condition per AREA)."""

    field: str = Field(..., examples=["trigger.branch"])
    operator: ConditionOperator = "eq"
    value: Any = Field(default=None, examples=["main"])
    then_reactions: list[ReactionSpec] = Field(default_factory=list)
    else_reactions: list[ReactionSpec] = Field(default_factory=list)


class WorkflowCreateRequest(BaseModel):
    """Create a new AREA workflow (1 Trigger + N linear REActions + optional IF/ELSE branches)."""

    name: str = Field(..., min_length=1, max_length=120, examples=["GitHub PR -> Discord"])
    description: str = Field(default="", max_length=500)
    enabled: bool = True
    trigger: TriggerSpec
    extra_triggers: list[TriggerSpec] = Field(default_factory=list, max_length=10)
    condition: ConditionSpec | None = None
    reactions: list[ReactionSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_at_least_one_reaction(self) -> "WorkflowCreateRequest":
        branch_count = 0
        if self.condition is not None:
            branch_count = len(self.condition.then_reactions) + len(self.condition.else_reactions)
        if len(self.reactions) + branch_count < 1:
            raise ValueError(
                "A workflow must contain at least one reaction (in reactions, then_reactions, or else_reactions)."
            )
        return self


class WorkflowUpdateRequest(BaseModel):
    """Partial update for an existing AREA workflow."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    enabled: bool | None = None
    trigger: TriggerSpec | None = None
    extra_triggers: list[TriggerSpec] | None = None
    condition: ConditionSpec | None = None
    clear_condition: bool = False
    reactions: list[ReactionSpec] | None = None


class WorkflowResponse(BaseModel):
    """Persisted AREA workflow."""

    id: UUID
    user_id: UUID
    name: str
    description: str
    enabled: bool
    trigger: TriggerSpec
    extra_triggers: list[TriggerSpec] = Field(default_factory=list)
    condition: ConditionSpec | None = None
    reactions: list[ReactionSpec]
    created_at: datetime
    updated_at: datetime


class WorkflowIssue(BaseModel):
    """Typed, node-targeted validation or preflight diagnostic for Web/Mobile clients."""

    code: ErrorCode
    layer: Literal["structure", "catalog", "interpolation", "health", "credentials", "runtime"]
    severity: Literal["error", "warning"] = "error"
    node_id: str | None = None
    service: str | None = None
    field: str | None = None
    message: str
    action_hint: ActionHint | None = None


class PreflightCheck(BaseModel):
    """Single named verification outcome inside a PreflightReport."""

    layer: Literal["structure", "catalog", "interpolation", "health", "credentials"]
    name: str
    ok: bool
    detail: str | None = None


class PreflightReport(BaseModel):
    """Structured 6-layer preflight diagnostic returned before saving, enabling, or running."""

    ok: bool
    blocking_errors: list[WorkflowIssue] = Field(default_factory=list)
    warnings: list[WorkflowIssue] = Field(default_factory=list)
    checks: list[PreflightCheck] = Field(default_factory=list)


class StepResultSchema(BaseModel):
    """Execution outcome for a single condition or reaction node."""

    step_id: str
    node_type: Literal["condition", "reaction"]
    service: str | None = None
    reaction: str | None = None
    status: StepStatus
    resolved_config: dict[str, Any] = Field(default_factory=dict)
    output: dict[str, Any] = Field(default_factory=dict)
    error_code: ErrorCode | None = None
    error_message: str | None = None
    attempts: int = 1
    retry_after: float | None = None
    duration_ms: int = 0


class WorkflowDryRunRequest(BaseModel):
    """Simulate a workflow execution without calling external service APIs."""

    trigger_payload: dict[str, Any] | None = None


class WorkflowExecuteRequest(BaseModel):
    """Trigger a real workflow execution (manual test or internal hook dispatch)."""

    trigger_payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, max_length=255)
    resume_from_step: str | None = Field(default=None, max_length=64)
    initial_context: dict[str, Any] | None = None
    async_mode: bool | None = Field(
        default=None,
        description="If true, enqueue the run on Redis for async worker execution and return immediately.",
    )


class WorkflowRunResponse(BaseModel):
    """Result returned by /dry-run and /execute endpoints."""

    area_id: UUID
    log_id: int | None = None
    dry_run: bool = False
    status: RunStatus
    idempotency_key: str | None = None
    steps_count: int = 0
    step_results: list[StepResultSchema] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    error_code: ErrorCode | None = None
    error_message: str | None = None
    retry_after: float | None = None
    resume_from_step: str | None = None
    duration_ms: int = 0
    executed_at: datetime


class ExecutionLogResponse(BaseModel):
    """Single workflow execution log entry (MVP-04 / MVP-17 / MVP-19)."""

    id: int
    area_id: UUID
    status: RunStatus
    steps_count: int
    trigger_payload: dict[str, Any] = Field(default_factory=dict)
    step_results: list[dict[str, Any]] = Field(default_factory=list)
    error_code: ErrorCode | None = None
    error_message: str | None = None
    duration_ms: int | None = None
    executed_at: datetime
