import asyncio
import signal
import time
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime
from typing import Any

from redis.asyncio import Redis

from src.clients.connectors import get_connector_client
from src.db.session import dispose_engine, get_session_factory
from src.dependencies.auth import get_credential_provider
from src.engine.broker import RedisWorkflowBroker, WorkflowJob
from src.engine.policies import IConnectorGateway, ICredentialProvider, IExecutionLogSink
from src.engine.runner import WorkflowRunner
from src.hooks.config import get_hook_settings
from src.logger.logger import logger as AppLogger
from src.repositories.workflow_repository import PostgresWorkflowRepository
from src.schemas.workflows import WorkflowRunResponse
from src.worker_config import WorkerSettings, get_worker_settings

log = AppLogger("worker")

WORKER_HEARTBEAT_KEY = "area:worker:heartbeat"

SessionFactory = Callable[[], AbstractAsyncContextManager[Any]]


class WorkflowWorker:
    """Dedicated async worker consuming WorkflowJobs from Redis and persisting ExecutionLogs."""

    def __init__(
        self,
        *,
        broker: RedisWorkflowBroker,
        connector_gateway: IConnectorGateway,
        credential_provider: ICredentialProvider,
        session_factory: SessionFactory | None = None,
        log_sink: IExecutionLogSink | None = None,
        settings: WorkerSettings | None = None,
    ) -> None:
        self._broker = broker
        self._connectors = connector_gateway
        self._credentials = credential_provider
        self._session_factory = session_factory
        self._log_sink = log_sink
        self._settings = settings or get_worker_settings()
        self._runner = WorkflowRunner(
            connector_gateway=self._connectors,
            credential_provider=self._credentials,
            timeout_policy=self._settings.to_timeout_policy(),
            retry_policy=self._settings.to_retry_policy(),
        )

    async def _persist_outcome(self, job: WorkflowJob, result: WorkflowRunResponse) -> int | None:
        step_dicts = [step.model_dump(mode="json") for step in result.step_results]

        async def _write(sink: IExecutionLogSink) -> int | None:
            if job.log_id is not None:
                updated = await sink.update_run(
                    log_id=job.log_id,
                    status=result.status,
                    steps_count=result.steps_count,
                    step_results=step_dicts,
                    error_code=result.error_code,
                    error_message=result.error_message,
                    duration_ms=result.duration_ms,
                    idempotency_key=result.idempotency_key or job.idempotency_key,
                )
                if updated:
                    return job.log_id
            return await sink.record_run(
                area_id=job.area_id,
                hook_id=job.hook_id,
                status=result.status,
                steps_count=result.steps_count,
                trigger_payload=job.trigger_payload,
                step_results=step_dicts,
                error_code=result.error_code,
                error_message=result.error_message,
                duration_ms=result.duration_ms,
                idempotency_key=result.idempotency_key or job.idempotency_key,
            )

        if self._log_sink is not None:
            return await _write(self._log_sink)

        if self._session_factory is None:
            return job.log_id

        async with self._session_factory() as session:
            repo = PostgresWorkflowRepository(session)
            return await _write(repo)

    async def process_job(self, job: WorkflowJob) -> WorkflowRunResponse:
        """Execute one WorkflowJob with configured timeouts/retries and persist its ExecutionLog."""
        started = time.monotonic()
        try:
            result = await self._runner.execute(
                area_id=job.area_id,
                user_id=job.user_id,
                workflow=job.workflow,
                trigger_payload=job.trigger_payload,
                dry_run=False,
                idempotency_key=job.idempotency_key,
                resume_from_step=job.resume_from_step,
                initial_context=job.initial_context,
            )
        except Exception as exc:
            elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
            result = WorkflowRunResponse(
                area_id=job.area_id,
                log_id=job.log_id,
                dry_run=False,
                status="failed",
                idempotency_key=job.idempotency_key,
                steps_count=0,
                step_results=[],
                error_code="INTERNAL_ERROR",
                error_message=f"Worker execution error ({type(exc).__name__}).",
                duration_ms=elapsed_ms,
                executed_at=datetime.now(UTC),
            )

        persisted_log_id = await self._persist_outcome(job, result)
        return result.model_copy(update={"log_id": persisted_log_id})

    async def _refresh_heartbeat(self) -> None:
        """Publish a short-lived worker liveness key in Redis for /health checks."""
        redis_client = getattr(self._broker, "_redis", None)
        if redis_client is None or not hasattr(redis_client, "set"):
            return
        ttl_sec = max(15, self._settings.worker_brpop_timeout_sec * 3 + 5)
        try:
            await redis_client.set(WORKER_HEARTBEAT_KEY, datetime.now(UTC).isoformat(), ex=ttl_sec)
        except Exception:
            pass

    async def _clear_heartbeat(self) -> None:
        redis_client = getattr(self._broker, "_redis", None)
        if redis_client is None or not hasattr(redis_client, "delete"):
            return
        try:
            await redis_client.delete(WORKER_HEARTBEAT_KEY)
        except Exception:
            pass

    async def run_once(self) -> bool:
        """Pop and process a single job from Redis; returns True if a job was processed."""
        job = await self._broker.pop(timeout_sec=self._settings.worker_brpop_timeout_sec)
        if job is None:
            return False
        await self.process_job(job)
        return True

    async def run_forever(self, stop_event: asyncio.Event | None = None) -> None:
        """Continuously consume jobs from Redis until `stop_event` is set, then drain gracefully."""
        stop = stop_event or asyncio.Event()
        semaphore = asyncio.Semaphore(self._settings.worker_max_concurrent_jobs)
        in_flight: set[asyncio.Task[WorkflowRunResponse]] = set()

        log.log(
            f"AREA worker started (queue={self._broker.queue_key}, "
            f"step_timeout={self._settings.worker_step_timeout_sec}s, "
            f"run_timeout={self._settings.worker_run_timeout_sec}s, "
            f"max_retries={self._settings.worker_max_retries})",
            "INFO",
        )

        async def _run_guarded(job: WorkflowJob) -> WorkflowRunResponse:
            async with semaphore:
                return await self.process_job(job)

        await self._refresh_heartbeat()

        while not stop.is_set():
            await self._refresh_heartbeat()
            try:
                job = await self._broker.pop(timeout_sec=self._settings.worker_brpop_timeout_sec)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                log.log(f"Worker Redis pop error: {type(exc).__name__}", "ERROR")
                await asyncio.sleep(1.0)
                continue

            if job is None:
                continue

            task = asyncio.create_task(_run_guarded(job))
            in_flight.add(task)
            task.add_done_callback(in_flight.discard)

        if in_flight:
            log.log(f"Draining {len(in_flight)} in-flight worker job(s)...", "INFO")
            try:
                await asyncio.wait_for(
                    asyncio.gather(*in_flight, return_exceptions=True),
                    timeout=self._settings.worker_shutdown_grace_sec,
                )
            except TimeoutError:
                log.log("Worker shutdown grace timeout reached; cancelling remaining jobs.", "WARN")
                for task in in_flight:
                    task.cancel()
                await asyncio.gather(*in_flight, return_exceptions=True)

        await self._clear_heartbeat()
        log.log("AREA worker stopped.", "INFO")


def _install_signal_handlers(stop_event: asyncio.Event) -> None:
    loop = asyncio.get_running_loop()

    def _trigger_stop() -> None:
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _trigger_stop)
        except NotImplementedError:
            signal.signal(sig, lambda _s, _f: stop_event.set())


async def main() -> None:
    """Entrypoint for the standalone AREA worker container (`python -m src.worker`)."""
    worker_settings = get_worker_settings()
    hook_settings = get_hook_settings()
    if not hook_settings.redis_url:
        raise RuntimeError("REDIS_URL must be configured to run the AREA worker.")

    # BRPOP blocks up to worker_brpop_timeout_sec; socket_timeout must strictly exceed it.
    brpop_socket_timeout = max(
        hook_settings.redis_socket_timeout_sec,
        float(worker_settings.worker_brpop_timeout_sec) + 2.0,
    )
    redis_client = Redis.from_url(
        hook_settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
        socket_connect_timeout=hook_settings.redis_socket_timeout_sec,
        socket_timeout=brpop_socket_timeout,
    )

    broker = RedisWorkflowBroker(redis_client, worker_settings)
    connectors = get_connector_client()
    credentials = get_credential_provider()
    session_factory = get_session_factory()

    worker = WorkflowWorker(
        broker=broker,
        connector_gateway=connectors,
        credential_provider=credentials,
        session_factory=session_factory,
        settings=worker_settings,
    )

    stop_event = asyncio.Event()
    _install_signal_handlers(stop_event)

    try:
        await worker.run_forever(stop_event=stop_event)
    finally:
        await redis_client.aclose()
        await connectors.aclose()
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
