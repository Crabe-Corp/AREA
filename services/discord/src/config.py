from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class DiscordServiceSettings(BaseSettings):
    """Runtime settings for the stateless Discord connector microservice.

    User Discord tokens / webhook URLs are NEVER configured here; they are supplied
    dynamically per request by the core API from user-configured credentials.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "discord"
    service_version: str = "0.1.0"
    discord_api_base_url: str = "https://discord.com/api/v10"
    http_timeout_sec: float = 10.0
    internal_service_secret: str = ""


@lru_cache
def get_settings() -> DiscordServiceSettings:
    """Return cached runtime settings for the Discord microservice."""
    return DiscordServiceSettings()
