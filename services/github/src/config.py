from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class GitHubServiceSettings(BaseSettings):
    """Runtime settings for the stateless GitHub connector microservice.

    User GitHub tokens and hook webhook secrets are NEVER configured here; they are
    supplied dynamically per request by the core API from user-configured credentials.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "github"
    service_version: str = "0.1.0"
    github_api_base_url: str = "https://api.github.com"
    http_timeout_sec: float = 10.0
    internal_service_secret: str = ""


@lru_cache
def get_settings() -> GitHubServiceSettings:
    """Return cached runtime settings for the GitHub microservice."""
    return GitHubServiceSettings()
