import hmac
import re
from typing import Annotated
from urllib.parse import urlparse

from fastapi import Depends, Header, HTTPException, status

from src.config import DiscordServiceSettings, get_settings

ALLOWED_DISCORD_WEBHOOK_HOSTS = frozenset(
    {
        "discord.com",
        "discordapp.com",
        "canary.discord.com",
        "ptb.discord.com",
    }
)
DISCORD_WEBHOOK_PATH_RE = re.compile(r"^/api(?:/v\d+)?/webhooks/\d+/[A-Za-z0-9_-]+$")
SNOWFLAKE_RE = re.compile(r"^\d{17,22}$")


def verify_internal_token(
    settings: Annotated[DiscordServiceSettings, Depends(get_settings)],
    x_internal_token: Annotated[str | None, Header(alias="X-Internal-Token")] = None,
) -> None:
    """Verify the shared internal service token on Epsilon_network when configured."""
    expected = settings.internal_service_secret
    if not expected:
        return
    if not x_internal_token or not hmac.compare_digest(x_internal_token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing internal service token.",
        )


def validate_discord_webhook_url(raw_url: str) -> str:
    """Validate that a user-provided webhook URL targets Discord HTTPS webhooks only (anti-SSRF)."""
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme != "https":
        raise ValueError("Discord webhook URL must use https.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Discord webhook URL must not contain userinfo.")
    if parsed.port is not None and parsed.port != 443:
        raise ValueError("Discord webhook URL must not specify a custom port.")
    if parsed.hostname not in ALLOWED_DISCORD_WEBHOOK_HOSTS:
        raise ValueError("Discord webhook URL host is not an allowed Discord domain.")
    if not DISCORD_WEBHOOK_PATH_RE.match(parsed.path):
        raise ValueError("Discord webhook URL path is not a valid Discord webhook endpoint.")

    return f"https://{parsed.hostname}{parsed.path}"


def validate_snowflake(value: str, field_name: str = "channel_id") -> str:
    """Validate that a Discord identifier is a numeric Snowflake ID."""
    cleaned = value.strip()
    if not SNOWFLAKE_RE.match(cleaned):
        raise ValueError(f"{field_name} must be a valid Discord Snowflake ID (17-22 digits).")
    return cleaned
