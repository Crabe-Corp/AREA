from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.engine.policies import RetryPolicy, TimeoutPolicy


class WorkerSettings(BaseSettings):
    """Environment-driven configuration for the Redis broker and async worker (ENG-ASYNC)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    redis_url: str = "redis://localhost:6379"
    redis_socket_timeout_sec: float = Field(default=5.0, ge=0.5, le=60.0)

    worker_queue_name: str = "area:workflow:jobs"
    worker_async_execution_enabled: bool = True
    worker_async_api_default: bool = False

    worker_brpop_timeout_sec: int = Field(default=2, ge=1, le=30)
    worker_max_concurrent_jobs: int = Field(default=10, ge=1, le=100)

    worker_step_timeout_sec: float = Field(default=10.0, ge=0.1, le=300.0)
    worker_run_timeout_sec: float = Field(default=60.0, ge=0.5, le=600.0)
    worker_max_retries: int = Field(default=2, ge=0, le=10)
    worker_retry_base_delay_sec: float = Field(default=0.25, ge=0.0, le=30.0)
    worker_retry_max_wait_sec: float = Field(default=2.0, ge=0.0, le=60.0)
    worker_shutdown_grace_sec: float = Field(default=10.0, ge=0.5, le=120.0)

    def to_timeout_policy(self) -> TimeoutPolicy:
        """Build a TimeoutPolicy from worker environment settings."""
        return TimeoutPolicy(
            step_timeout_sec=self.worker_step_timeout_sec,
            run_timeout_sec=self.worker_run_timeout_sec,
        )

    def to_retry_policy(self) -> RetryPolicy:
        """Build a RetryPolicy from worker environment settings."""
        return RetryPolicy(
            max_retries=self.worker_max_retries,
            base_delay_sec=self.worker_retry_base_delay_sec,
            max_inline_wait_sec=self.worker_retry_max_wait_sec,
        )


@lru_cache
def get_worker_settings() -> WorkerSettings:
    """Return cached WorkerSettings loaded from environment variables."""
    return WorkerSettings()
