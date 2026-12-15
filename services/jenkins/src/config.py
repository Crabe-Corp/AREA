from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class JenkinsServiceSettings(BaseSettings):
    """Runtime settings for the stateless Jenkins connector microservice.

    User Jenkins URLs, usernames, and API tokens are NEVER configured here; they are
    supplied dynamically per request by the core API from user-configured credentials.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "jenkins"
    service_version: str = "0.1.0"
    http_timeout_sec: float = 10.0
    internal_service_secret: str = ""


@lru_cache
def get_settings() -> JenkinsServiceSettings:
    """Return cached runtime settings for the Jenkins microservice."""
    return JenkinsServiceSettings()
