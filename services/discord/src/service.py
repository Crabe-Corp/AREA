import hashlib
from typing import Any

from fastapi import HTTPException, status
from pydantic import ValidationError

from src.client import DiscordRestClient
from src.schemas import (
    DiscordCredentials,
    ExecuteReactionRequest,
    ExecuteReactionResponse,
    ManifestAction,
    ManifestParameter,
    ManifestReaction,
    NewMessageActionConfig,
    PollActionRequest,
    PollActionResponse,
    SendMessageReactionConfig,
    ServiceManifest,
    TriggerEvent,
    VerifyCredentialsResponse,
)

MAX_EMBED_COLOR = 0xFFFFFF


def build_manifest() -> ServiceManifest:
    """Return the official Discord service discovery manifest (aligned with backend catalog)."""
    return ServiceManifest(
        name="discord",
        display_name="Discord",
        auth_type="api_key",
        actions=[
            ManifestAction(
                name="new_message",
                description="Triggered when a new message is posted in a Discord channel (optional prefix/keyword)",
                trigger_types=["poll"],
                parameters=[
                    ManifestParameter(
                        name="channel_id",
                        description="Target Discord channel Snowflake ID",
                        type="string",
                        required=True,
                    ),
                    ManifestParameter(
                        name="prefix",
                        description="Optional message prefix filter (e.g. !deploy)",
                        type="string",
                        required=False,
                    ),
                    ManifestParameter(
                        name="keyword",
                        description="Optional case-insensitive keyword filter",
                        type="string",
                        required=False,
                    ),
                    ManifestParameter(
                        name="ignore_bots",
                        description="Ignore messages sent by bots to avoid loops",
                        type="boolean",
                        required=False,
                    ),
                ],
                output_keys=["message_id", "content", "author", "channel_id", "created_at"],
            )
        ],
        reactions=[
            ManifestReaction(
                name="send_message",
                description="Send a message or rich embed to a Discord channel",
                parameters=[
                    ManifestParameter(
                        name="channel_id",
                        description="Target Discord channel Snowflake ID (required with Bot Token)",
                        type="string",
                        required=False,
                    ),
                    ManifestParameter(
                        name="content",
                        description="Message text content (supports {{ trigger.* }} interpolation)",
                        type="string",
                        required=False,
                    ),
                    ManifestParameter(
                        name="embed_title",
                        description="Optional rich embed title",
                        type="string",
                        required=False,
                    ),
                    ManifestParameter(
                        name="embed_description",
                        description="Optional rich embed description",
                        type="string",
                        required=False,
                    ),
                    ManifestParameter(
                        name="embed_color",
                        description="Optional embed color as integer or hex string (e.g. #FF0000)",
                        type="string",
                        required=False,
                    ),
                ],
                output_keys=["message_id", "channel_id", "timestamp"],
            )
        ],
    )


def parse_embed_color(color: int | str | None) -> int | None:
    """Convert an integer or hex color string (#RRGGBB / 0xRRGGBB) into a Discord RGB int."""
    if color is None or color == "":
        return None
    if isinstance(color, bool):
        raise TypeError("embed_color must be an integer or hex string.")
    if isinstance(color, int):
        parsed = color
    else:
        raw = color.strip().lower()
        if raw.startswith("#"):
            raw = raw[1:]
        elif raw.startswith("0x"):
            raw = raw[2:]
        try:
            parsed = int(raw, 16)
        except ValueError as exc:
            raise ValueError(f"Invalid embed_color value: {color!r}") from exc

    if not 0 <= parsed <= MAX_EMBED_COLOR:
        raise ValueError("embed_color must be between 0x000000 and 0xFFFFFF.")
    return parsed


def _compute_event_hash(channel_id: str, message_id: str) -> str:
    digest = hashlib.sha256(f"discord:new_message:{channel_id}:{message_id}".encode())
    return digest.hexdigest()


def _message_matches_filters(message: dict[str, Any], config: NewMessageActionConfig) -> bool:
    author = message.get("author") or {}
    if config.ignore_bots and author.get("bot", False):
        return False

    content = str(message.get("content") or "")
    if config.prefix and not content.startswith(config.prefix):
        return False
    return not (config.keyword and config.keyword.lower() not in content.lower())


def _normalize_message_event(message: dict[str, Any], channel_id: str) -> TriggerEvent:
    message_id = str(message["id"])
    author_obj = message.get("author") or {}
    author_name = str(author_obj.get("username") or author_obj.get("id") or "unknown")
    return TriggerEvent(
        event_id=message_id,
        event_hash=_compute_event_hash(channel_id, message_id),
        payload={
            "message_id": message_id,
            "content": str(message.get("content") or ""),
            "author": author_name,
            "channel_id": str(message.get("channel_id") or channel_id),
            "created_at": str(message.get("timestamp") or ""),
        },
    )


def _build_discord_message_payload(config: SendMessageReactionConfig) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if config.content:
        payload["content"] = config.content

    if config.embed_title or config.embed_description:
        embed: dict[str, Any] = {}
        if config.embed_title:
            embed["title"] = config.embed_title
        if config.embed_description:
            embed["description"] = config.embed_description
        color = parse_embed_color(config.embed_color)
        if color is not None:
            embed["color"] = color
        payload["embeds"] = [embed]

    return payload


def _format_validation_error(exc: ValidationError) -> list[dict[str, Any]]:
    return [
        {"loc": list(err["loc"]), "msg": err["msg"], "type": err["type"]}
        for err in exc.errors(include_context=False)
    ]


class DiscordConnectorService:
    """Orchestrates Discord Action polling, REAction execution, and user token checks."""

    def __init__(self, client: DiscordRestClient) -> None:
        self._client = client

    async def verify_credentials(self, credentials: DiscordCredentials) -> VerifyCredentialsResponse:
        """Verify that a user-configured Discord Bot Token is accepted by Discord."""
        if credentials.bot_token is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="credentials.bot_token is required to verify Discord bot credentials.",
            )
        bot_user = await self._client.get_current_bot_user(credentials.bot_token.get_secret_value())
        return VerifyCredentialsResponse(
            valid=True,
            bot_id=str(bot_user.get("id", "")),
            username=str(bot_user.get("username", "")),
        )

    async def poll_new_messages(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Discord channel for new messages using the user's Bot Token."""
        if request.credentials.bot_token is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="credentials.bot_token is required for discord.new_message.",
            )
        try:
            config = NewMessageActionConfig.model_validate(request.config)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=_format_validation_error(exc),
            ) from exc

        raw_messages = await self._client.fetch_channel_messages(
            bot_token=request.credentials.bot_token.get_secret_value(),
            channel_id=config.channel_id,
            after=request.cursor,
            limit=config.limit,
        )
        if not raw_messages:
            return PollActionResponse(
                events=[],
                next_cursor=request.cursor,
                last_event_hash=request.last_event_hash,
            )

        ordered = sorted(raw_messages, key=lambda msg: int(msg["id"]))
        latest_id = str(ordered[-1]["id"])

        if request.cursor is None and config.bootstrap_latest:
            return PollActionResponse(
                events=[],
                next_cursor=latest_id,
                last_event_hash=_compute_event_hash(config.channel_id, latest_id),
            )

        events: list[TriggerEvent] = []
        for msg in ordered:
            if not _message_matches_filters(msg, config):
                continue
            event = _normalize_message_event(msg, config.channel_id)
            if event.event_hash == request.last_event_hash:
                continue
            events.append(event)

        last_hash = events[-1].event_hash if events else request.last_event_hash
        return PollActionResponse(events=events, next_cursor=latest_id, last_event_hash=last_hash)

    async def execute_send_message(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Send a Discord message or embed using the user's Bot Token or Webhook URL."""
        try:
            config = SendMessageReactionConfig.model_validate(request.config)
            payload = _build_discord_message_payload(config)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=_format_validation_error(exc),
            ) from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc

        if request.credentials.webhook_url is not None:
            result = await self._client.send_webhook_message(
                webhook_url=request.credentials.webhook_url.get_secret_value(),
                payload=payload,
            )
        elif request.credentials.bot_token is not None:
            if not config.channel_id:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="config.channel_id is required when using credentials.bot_token.",
                )
            result = await self._client.send_channel_message(
                bot_token=request.credentials.bot_token.get_secret_value(),
                channel_id=config.channel_id,
                payload=payload,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Either credentials.bot_token or credentials.webhook_url must be provided.",
            )

        message_id = str(result.get("id", "")) or None
        return ExecuteReactionResponse(
            status="success",
            external_id=message_id,
            output={
                "message_id": message_id or "",
                "channel_id": str(result.get("channel_id") or config.channel_id or ""),
                "timestamp": str(result.get("timestamp") or ""),
            },
        )
