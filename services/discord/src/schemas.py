from typing import Any, Literal

from pydantic import BaseModel, Field, SecretStr, field_validator, model_validator

from src.security import validate_discord_webhook_url, validate_snowflake


class HealthResponse(BaseModel):
    """Health check payload exposed by the microservice."""

    status: Literal["ok"] = "ok"
    service: str = "discord"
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
    trigger_types: list[Literal["poll", "webhook"]] = Field(default_factory=lambda: ["poll"])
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

    name: str = "discord"
    display_name: str = "Discord"
    auth_type: Literal["api_key"] = "api_key"
    actions: list[ManifestAction]
    reactions: list[ManifestReaction]


class DiscordCredentials(BaseModel):
    """User-supplied Discord credentials passed per request (never stored or logged here)."""

    bot_token: SecretStr | None = None
    webhook_url: SecretStr | None = None

    @field_validator("webhook_url")
    @classmethod
    def check_webhook_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        validated = validate_discord_webhook_url(value.get_secret_value())
        return SecretStr(validated)


class VerifyCredentialsRequest(BaseModel):
    """Validate a user-supplied Discord Bot Token."""

    credentials: DiscordCredentials


class VerifyCredentialsResponse(BaseModel):
    """Verified Discord bot identity."""

    valid: bool = True
    bot_id: str
    username: str


class NewMessageActionConfig(BaseModel):
    """Configuration for the discord.new_message polling trigger."""

    channel_id: str
    prefix: str | None = Field(default=None, max_length=100)
    keyword: str | None = Field(default=None, max_length=200)
    ignore_bots: bool = True
    bootstrap_latest: bool = True
    limit: int = Field(default=50, ge=1, le=100)

    @field_validator("channel_id")
    @classmethod
    def check_channel_id(cls, value: str) -> str:
        return validate_snowflake(value, "channel_id")


class PollActionRequest(BaseModel):
    """Generic polling request received from the core API / hook worker."""

    credentials: DiscordCredentials
    config: dict[str, Any] = Field(default_factory=dict)
    cursor: str | None = None
    last_event_hash: str | None = None

    @field_validator("cursor")
    @classmethod
    def check_cursor(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        return validate_snowflake(value, "cursor")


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


class SendMessageReactionConfig(BaseModel):
    """Configuration for the discord.send_message REAction."""

    channel_id: str | None = None
    content: str | None = Field(default=None, max_length=2000)
    embed_title: str | None = Field(default=None, max_length=256)
    embed_description: str | None = Field(default=None, max_length=4096)
    embed_color: int | str | None = None

    @field_validator("channel_id")
    @classmethod
    def check_channel_id(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        return validate_snowflake(value, "channel_id")

    @model_validator(mode="after")
    def check_message_body_present(self) -> "SendMessageReactionConfig":
        has_content = bool(self.content and self.content.strip())
        has_embed = bool(
            (self.embed_title and self.embed_title.strip())
            or (self.embed_description and self.embed_description.strip())
        )
        if not has_content and not has_embed:
            raise ValueError(
                "At least one of 'content', 'embed_title', or 'embed_description' must be non-empty."
            )
        return self


class ExecuteReactionRequest(BaseModel):
    """Generic REAction execution request received from the core AREA engine."""

    credentials: DiscordCredentials
    config: dict[str, Any] = Field(default_factory=dict)


class ExecuteReactionResponse(BaseModel):
    """Execution result returned to the core AREA engine."""

    status: Literal["success"] = "success"
    external_id: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)
