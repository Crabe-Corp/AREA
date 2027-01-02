from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """Runtime configuration for AI-NODE (mode switch, cost bounds, cache, and quotas).

    User LLM API keys are NEVER stored in server environment variables; every user
    configures their own provider credentials encrypted at rest (AES-256-GCM).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ai_mode: Literal["deterministic", "real"] = "real"
    ai_max_input_chars: int = 8000
    ai_max_output_tokens: int = 1024
    ai_timeout_sec: float = 45.0
    ai_daily_quota_per_user: int = 50
    ai_cache_ttl_sec: int = 3600

    ai_guard_enabled: bool = True
    ai_guard_mode: Literal["block", "flag"] = "block"
    ai_guard_pii_masking: bool = True
    ai_guard_log_redaction: bool = True
    ai_guard_restore_pii_in_output: bool = True

    ai_agent_max_iterations: int = 5
    ai_agent_memory_ttl_sec: int = 3600
    ai_agent_memory_max_messages: int = 20

    ai_db_allow_private_hosts: bool = False
    ai_db_default_max_rows: int = 50
    ai_db_max_rows_limit: int = 200
    ai_db_statement_timeout_ms: int = 5000
    ai_db_internal_host_blocklist: str = ""

    ai_default_openai_model: str = "gpt-4o-mini"
    ai_default_gemini_model: str = "gemini-2.5-flash"
    ai_default_anthropic_model: str = "claude-sonnet-4-5-20250929"
    ai_default_openai_base_url: str = "https://api.openai.com/v1"
    ai_default_gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    ai_default_anthropic_base_url: str = "https://api.anthropic.com/v1"


@lru_cache
def get_ai_settings() -> AISettings:
    """Return cached runtime settings for AI-NODE."""
    return AISettings()
