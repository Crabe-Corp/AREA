from typing import Any, Literal

from pydantic import BaseModel, Field, SecretStr, field_validator

from src.security import validate_github_identifier


class HealthResponse(BaseModel):
    """Health check payload exposed by the microservice."""

    status: Literal["ok"] = "ok"
    service: str = "github"
    version: str


class ManifestParameter(BaseModel):
    """Input configuration parameter metadata for an Action or REAction."""

    name: str
    description: str
    type: str
    required: bool = False


class ManifestAction(BaseModel):
    """Trigger Action metadata exposed via /manifest."""

    name: str
    description: str
    trigger_types: list[Literal["poll", "webhook"]] = Field(default_factory=lambda: ["webhook", "poll"])
    parameters: list[ManifestParameter] = Field(default_factory=list)
    output_keys: list[str] = Field(default_factory=list)


class ManifestReaction(BaseModel):
    """REAction metadata exposed via /manifest."""

    name: str
    description: str
    parameters: list[ManifestParameter] = Field(default_factory=list)
    output_keys: list[str] = Field(default_factory=list)


class ServiceManifest(BaseModel):
    """Service Discovery manifest consumed by the core API."""

    name: str = "github"
    display_name: str = "GitHub"
    auth_type: Literal["oauth2"] = "oauth2"
    actions: list[ManifestAction]
    reactions: list[ManifestReaction]


class GitHubCredentials(BaseModel):
    """User-supplied GitHub OAuth2/PAT token passed per request (never stored or logged)."""

    access_token: SecretStr | None = None


class VerifyCredentialsRequest(BaseModel):
    """Validate a user-supplied GitHub token."""

    credentials: GitHubCredentials


class VerifyCredentialsResponse(BaseModel):
    """Verified GitHub user identity and token scopes."""

    valid: bool = True
    user_id: str
    login: str
    scopes: list[str] = Field(default_factory=list)


class PullRequestActionConfig(BaseModel):
    """Configuration for github.pull_request_opened polling."""

    owner: str
    repo: str
    base_branch: str | None = Field(default=None, max_length=255)
    bootstrap_latest: bool = True
    limit: int = Field(default=30, ge=1, le=100)

    @field_validator("owner")
    @classmethod
    def check_owner(cls, value: str) -> str:
        return validate_github_identifier(value, "owner")

    @field_validator("repo")
    @classmethod
    def check_repo(cls, value: str) -> str:
        return validate_github_identifier(value, "repo")


class IssueActionConfig(BaseModel):
    """Configuration for github.issue_created polling."""

    owner: str
    repo: str
    label: str | None = Field(default=None, max_length=100)
    bootstrap_latest: bool = True
    limit: int = Field(default=30, ge=1, le=100)

    @field_validator("owner")
    @classmethod
    def check_owner(cls, value: str) -> str:
        return validate_github_identifier(value, "owner")

    @field_validator("repo")
    @classmethod
    def check_repo(cls, value: str) -> str:
        return validate_github_identifier(value, "repo")


class PollActionRequest(BaseModel):
    """Generic polling request received from the core API / hook worker."""

    credentials: GitHubCredentials
    config: dict[str, Any] = Field(default_factory=dict)
    cursor: str | None = None
    last_event_hash: str | None = None


class TriggerEvent(BaseModel):
    """Normalized trigger event returned to the core AREA engine."""

    event_id: str
    event_hash: str
    payload: dict[str, Any]


class PollActionResponse(BaseModel):
    """Polling response with deduplicated events and updated cursor state."""

    events: list[TriggerEvent] = Field(default_factory=list)
    next_cursor: str | None = None
    last_event_hash: str | None = None


class WebhookParseRequest(BaseModel):
    """Incoming GitHub webhook verification and normalization payload."""

    raw_body: str
    signature_256: str | None = None
    event_type: str
    delivery_id: str | None = None
    webhook_secret: SecretStr


class WebhookParseResponse(BaseModel):
    """Normalized webhook result returned to the core API."""

    handled: bool
    action: str | None = None
    event: TriggerEvent | None = None
    message: str | None = None


class CreateIssueReactionConfig(BaseModel):
    """Configuration for github.create_issue REAction."""

    owner: str
    repo: str
    title: str = Field(..., min_length=1, max_length=256)
    body: str | None = Field(default=None, max_length=65536)
    labels: list[str] = Field(default_factory=list)

    @field_validator("owner")
    @classmethod
    def check_owner(cls, value: str) -> str:
        return validate_github_identifier(value, "owner")

    @field_validator("repo")
    @classmethod
    def check_repo(cls, value: str) -> str:
        return validate_github_identifier(value, "repo")


class CommentPrOrIssueReactionConfig(BaseModel):
    """Configuration for github.comment_pr_or_issue REAction."""

    owner: str
    repo: str
    number: int = Field(..., ge=1)
    body: str = Field(..., min_length=1, max_length=65536)

    @field_validator("owner")
    @classmethod
    def check_owner(cls, value: str) -> str:
        return validate_github_identifier(value, "owner")

    @field_validator("repo")
    @classmethod
    def check_repo(cls, value: str) -> str:
        return validate_github_identifier(value, "repo")


class ExecuteReactionRequest(BaseModel):
    """Generic REAction execution request received from the core AREA engine."""

    credentials: GitHubCredentials
    config: dict[str, Any] = Field(default_factory=dict)


class ExecuteReactionResponse(BaseModel):
    """Execution result returned to the core AREA engine."""

    status: Literal["success"] = "success"
    external_id: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)
