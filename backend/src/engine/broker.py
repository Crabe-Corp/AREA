from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from src.schemas.workflows import WorkflowCreateRequest
from src.worker_config import WorkerSettings, get_worker_settings


class WorkflowJob(BaseModel):
    """Serializable job payload published onto the Redis broker for async worker execution."""

    job_id: str = Field(default_factory=lambda: str(uuid4()))
    area_id: UUID
    user_id: UUID
    hook_id: UUID | None = None
    log_id: int | None = None
    workflow: WorkflowCreateRequest
    trigger_payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = None
    resume_from_step: str | None = None
    initial_context: dict[str, Any] | None = None
    enqueued_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RedisWorkflowBroker:
    """Redis list-backed job broker decoupling API/Hooks from WorkerRunner execution."""

    def __init__(
        self,
        redis_client: Any,
        settings: WorkerSettings | None = None,
    ) -> None:
        self._redis = redis_client
        self._settings = settings or get_worker_settings()

    @property
    def queue_key(self) -> str:
        return self._settings.worker_queue_name

    async def enqueue(self, job: WorkflowJob) -> str:
        """Push a serialized WorkflowJob onto the Redis queue and return its job_id."""
        await self._redis.lpush(self.queue_key, job.model_dump_json())
        return job.job_id

    async def pop(self, timeout_sec: int | None = None) -> WorkflowJob | None:
        """Block up to `timeout_sec` for the next WorkflowJob, or return None on timeout."""
        effective_timeout = (
            timeout_sec if timeout_sec is not None else self._settings.worker_brpop_timeout_sec
        )
        item = await self._redis.brpop(self.queue_key, timeout=effective_timeout)
        if item is None:
            return None
        _, raw_payload = item
        if isinstance(raw_payload, bytes):
            raw_payload = raw_payload.decode("utf-8")
        return WorkflowJob.model_validate_json(raw_payload)

    async def queue_length(self) -> int:
        """Return the current number of queued workflow jobs."""
        return int(await self._redis.llen(self.queue_key))
