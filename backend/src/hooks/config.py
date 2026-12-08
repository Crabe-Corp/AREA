from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class HookSettings(BaseSettings):
    """Runtime settings for the autonomous hooks subsystem (MVP-11)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    redis_url: str = "redis://localhost:6379"
    redis_socket_timeout_sec: float = 1.0

    hooks_scheduler_enabled: bool = True
    hooks_startup_delay_sec: float = 2.0
    hooks_tick_interval_sec: float = 5.0
    hooks_batch_size: int = 50
    hooks_max_concurrent_polls: int = 10
    hooks_default_poll_interval_sec: int = 60
    hooks_min_poll_interval_sec: int = 10
    hooks_max_poll_interval_sec: int = 86_400
    hooks_max_backoff_sec: int = 3_600
    hooks_dedup_ttl_sec: int = 604_800
    hooks_lock_ttl_sec: int = 45
    hooks_max_webhook_body_bytes: int = 1_048_576
    hooks_public_base_url: str = ""

    hook_secret_encryption_key: str = ""
    internal_service_secret: str = ""

    @property
    def effective_encryption_key_material(self) -> str:
        """Return configured AES-256-GCM key material (prefers dedicated key, falls back to internal secret)."""
        dedicated = self.hook_secret_encryption_key.strip()
        if dedicated and not dedicated.startswith("[PUT_"):
            return dedicated
        internal = self.internal_service_secret.strip()
        if internal and not internal.startswith("[PUT_"):
            return internal
        return ""


@lru_cache
def get_hook_settings() -> HookSettings:
    """Return cached HookSettings loaded from environment variables."""
    return HookSettings()
