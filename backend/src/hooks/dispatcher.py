import time
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from src.engine.broker import RedisWorkflowBroker, WorkflowJob
from src.engine.policies import IExecutionLogSink
from src.engine.runner import WorkflowRunner
from src.hooks.schedule_poller import NormalizedTriggerEvent
from src.schemas.workflows import RunStatus, WorkflowCreateRequest, WorkflowRunResponse


@dataclass(frozen=True)
class DispatchResult:
    """Outcome of dispatching a deduplicated hook event to the workflow execution pipeline."""

    status: RunStatus
    execution_log_id: int | None
    run_response: WorkflowRunResponse | None = None


class IWorkflowTriggerDispatcher(Protocol):
    """Decoupling boundary between Hooks (MVP-11) and Async Worker Queue (ENG-ASYNC).

    In MVP-11, `InlineWorkflowDispatcher` executes WorkflowRunner directly and persists logs.
    In ENG-ASYNC, `RedisQueueWorkflowDispatcher` will enqueue a job on Redis without modifying
    the poller, scheduler, or webhook receiver.
    """

    async def dispatch(
        self,
        *,
        area_id: UUID,
        user_id: UUID,
        hook_id: UUID,
        workflow: WorkflowCreateRequest,
        event: NormalizedTriggerEvent,
    ) -> DispatchResult:
        """Dispatch one deduplicated trigger event for execution."""
        ...


class InlineWorkflowDispatcher:
    """Synchronous-in-process dispatcher executing WorkflowRunner and persisting ExecutionLog."""

    def __init__(
        self,
        runner: WorkflowRunner,
        log_sink: IExecutionLogSink,
    ) -> None:
        self._runner = runner
        self._log_sink = log_sink

    async def dispatch(
        self,
        *,
        area_id: UUID,
        user_id: UUID,
        hook_id: UUID,
        workflow: WorkflowCreateRequest,
        event: NormalizedTriggerEvent,
    ) -> DispatchResult:
        started = time.monotonic()
        idempotency_key = f"hook:{hook_id}:{event.event_hash}"
        result: WorkflowRunResponse | None = None
        unexpected_error: Exception | None = None
        log_id: int | None = None

        try:
            result = await self._runner.execute(
                area_id=area_id,
                user_id=user_id,
                workflow=workflow,
                trigger_payload=event.payload,
                dry_run=False,
                idempotency_key=idempotency_key,
            )
        except Exception as exc:
            unexpected_error = exc
            raise
        finally:
            if result is not None:
                log_id = await self._log_sink.record_run(
                    area_id=area_id,
                    hook_id=hook_id,
                    status=result.status,
                    steps_count=result.steps_count,
                    trigger_payload=event.payload,
                    step_results=[step.model_dump(mode="json") for step in result.step_results],
                    error_code=result.error_code,
                    error_message=result.error_message,
                    duration_ms=result.duration_ms,
                    idempotency_key=idempotency_key,
                )
                result = result.model_copy(update={"log_id": log_id})
            elif unexpected_error is not None:
                elapsed_ms = int((time.monotonic() - started) * 1000)
                await self._log_sink.record_run(
                    area_id=area_id,
                    hook_id=hook_id,
                    status="failed",
                    steps_count=0,
                    trigger_payload=event.payload,
                    step_results=[],
                    error_code="INTERNAL_ERROR",
                    error_message=f"Unexpected hook execution error ({type(unexpected_error).__name__}).",
                    duration_ms=elapsed_ms,
                    idempotency_key=idempotency_key,
                )

        assert result is not None
        return DispatchResult(
            status=result.status,
            execution_log_id=log_id,
            run_response=result,
        )


class RedisQueueWorkflowDispatcher:
    """Asynchronous dispatcher publishing hook events onto the Redis worker queue (ENG-ASYNC)."""

    def __init__(
        self,
        broker: RedisWorkflowBroker,
        log_sink: IExecutionLogSink,
    ) -> None:
        self._broker = broker
        self._log_sink = log_sink

    async def dispatch(
        self,
        *,
        area_id: UUID,
        user_id: UUID,
        hook_id: UUID,
        workflow: WorkflowCreateRequest,
        event: NormalizedTriggerEvent,
    ) -> DispatchResult:
        idempotency_key = f"hook:{hook_id}:{event.event_hash}"
        log_id = await self._log_sink.record_run(
            area_id=area_id,
            hook_id=hook_id,
            status="pending",
            steps_count=0,
            trigger_payload=event.payload,
            step_results=[],
            error_code=None,
            error_message=None,
            duration_ms=0,
            idempotency_key=idempotency_key,
        )
        job = WorkflowJob(
            area_id=area_id,
            user_id=user_id,
            hook_id=hook_id,
            log_id=log_id,
            workflow=workflow,
            trigger_payload=event.payload,
            idempotency_key=idempotency_key,
        )
        try:
            await self._broker.enqueue(job)
        except Exception as exc:
            await self._log_sink.update_run(
                log_id=log_id,
                status="failed",
                steps_count=0,
                step_results=[],
                error_code="INTERNAL_ERROR",
                error_message=f"Failed to enqueue hook job on Redis ({type(exc).__name__}).",
                duration_ms=0,
                idempotency_key=idempotency_key,
            )
            raise
        return DispatchResult(
            status="pending",
            execution_log_id=log_id,
            run_response=None,
        )
