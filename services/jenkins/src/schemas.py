from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, Field, SecretStr, field_validator, model_validator

from src.security import validate_jenkins_url, validate_job_name


class HealthResponse(BaseModel):
    """Health check payload exposed by the microservice."""

    status: Literal["ok"] = "ok"
    service: str = "jenkins"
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
    trigger_types: list[Literal["poll", "webhook"]] = Field(default_factory=lambda: ["poll", "webhook"])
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

    name: str = "jenkins"
    display_name: str = "Jenkins"
    auth_type: Literal["api_key"] = "api_key"
    actions: list[ManifestAction]
    reactions: list[ManifestReaction]


class JenkinsCredentials(BaseModel):
    """User-supplied Jenkins credentials passed per request (never stored or logged here)."""

    base_url: str
    username: str = Field(min_length=1, max_length=255)
    api_token: SecretStr
    webhook_secret: SecretStr | None = None

    @model_validator(mode="before")
    @classmethod
    def split_combined_api_token(cls, data: Any) -> Any:
        """Support 'username:api_token' packed into api_token when username is omitted."""
        if isinstance(data, dict) and not data.get("username"):
            raw_token = data.get("api_token")
            if isinstance(raw_token, str) and ":" in raw_token:
                user, tok = raw_token.split(":", 1)
                if user.strip() and tok.strip():
                    data = {**data, "username": user.strip(), "api_token": tok.strip()}
        return data

    @field_validator("base_url")
    @classmethod
    def check_base_url(cls, value: str) -> str:
        return validate_jenkins_url(value)


class VerifyCredentialsRequest(BaseModel):
    """Validate user-supplied Jenkins server URL, username, and API token."""

    credentials: JenkinsCredentials


class VerifyCredentialsResponse(BaseModel):
    """Verified Jenkins server identity."""

    valid: bool = True
    username: str
    jenkins_version: str | None = None


class BuildActionConfig(BaseModel):
    """Configuration for jenkins.build_finished and jenkins.deployment_started triggers."""

    job: str = Field(validation_alias=AliasChoices("job_name", "job"))
    status_filter: Literal["ANY", "SUCCESS", "FAILURE", "UNSTABLE", "ABORTED"] = "ANY"

    @field_validator("job")
    @classmethod
    def check_job(cls, value: str) -> str:
        return validate_job_name(value)

    @field_validator("status_filter", mode="before")
    @classmethod
    def normalize_status_filter(cls, value: Any) -> Any:
        if value is None or (isinstance(value, str) and not value.strip()):
            return "ANY"
        return str(value).strip().upper()


class PollActionRequest(BaseModel):
    """Generic polling request received from the core API / hook worker."""

    credentials: JenkinsCredentials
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


class TriggerJobReactionConfig(BaseModel):
    """Configuration for the jenkins.trigger_job REAction."""

    job: str = Field(validation_alias=AliasChoices("job_name", "job"))
    parameters: dict[str, Any] = Field(default_factory=dict)

    @field_validator("job")
    @classmethod
    def check_job(cls, value: str) -> str:
        return validate_job_name(value)


class StopBuildReactionConfig(BaseModel):
    """Configuration for the jenkins.stop_build REAction."""

    job: str = Field(validation_alias=AliasChoices("job_name", "job"))
    build_number: int | str | None = None

    @field_validator("job")
    @classmethod
    def check_job(cls, value: str) -> str:
        return validate_job_name(value)

    @field_validator("build_number", mode="before")
    @classmethod
    def normalize_build_number(cls, value: Any) -> str | None:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        cleaned = str(value).strip()
        if not cleaned.isdigit():
            raise ValueError("build_number must be a positive integer.")
        return cleaned


class GetBuildLogReactionConfig(BaseModel):
    """Configuration for the jenkins.get_build_log REAction."""

    job: str = Field(validation_alias=AliasChoices("job_name", "job"))
    build_number: int | str | None = None
    tail_lines: int = Field(default=30, ge=1, le=200)
    max_chars: int = Field(default=1500, ge=100, le=8000)

    @field_validator("job")
    @classmethod
    def check_job(cls, value: str) -> str:
        return validate_job_name(value)

    @field_validator("build_number", mode="before")
    @classmethod
    def normalize_build_number(cls, value: Any) -> str | None:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        cleaned = str(value).strip()
        if not cleaned.isdigit():
            raise ValueError("build_number must be a positive integer.")
        return cleaned


class JobToggleReactionConfig(BaseModel):
    """Configuration for jenkins.disable_job and jenkins.enable_job REActions."""

    job: str = Field(validation_alias=AliasChoices("job_name", "job"))

    @field_validator("job")
    @classmethod
    def check_job(cls, value: str) -> str:
        return validate_job_name(value)


class ExecuteReactionRequest(BaseModel):
    """Generic REAction execution request received from the core AREA engine."""

    credentials: JenkinsCredentials
    config: dict[str, Any] = Field(default_factory=dict)


class ExecuteReactionResponse(BaseModel):
    """Execution result returned to the core AREA engine."""

    status: Literal["success"] = "success"
    external_id: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)


class WebhookParseRequest(BaseModel):
    """Incoming Jenkins webhook payload to normalize into TriggerEvents."""

    action_name: str
    headers: dict[str, str] = Field(default_factory=dict)
    body: dict[str, Any] = Field(default_factory=dict)
    webhook_secret: SecretStr | None = None


class WebhookParseResponse(BaseModel):
    """Normalized events parsed from an incoming Jenkins webhook."""

    events: list[TriggerEvent] = Field(default_factory=list)
