import time
from datetime import UTC, datetime
from uuid import UUID

from pydantic import ValidationError

from src.engine.broker import RedisWorkflowBroker, WorkflowJob
from src.engine.policies import IExecutionLogSink
from src.engine.preflight import WorkflowPreflightService
from src.engine.runner import WorkflowRunner
from src.engine.validator import normalize_workflow_node_ids
from src.repositories.workflow_repository import IWorkflowRepository
from src.schemas.workflows import (
    ExecutionLogResponse,
    PreflightCheck,
    PreflightReport,
    WorkflowCreateRequest,
    WorkflowDryRunRequest,
    WorkflowExecuteRequest,
    WorkflowIssue,
    WorkflowResponse,
    WorkflowRunResponse,
    WorkflowUpdateRequest,
)


class WorkflowPreflightFailedError(Exception):
    """Raised when a workflow fails preflight validation before persistence or activation."""

    def __init__(self, report: PreflightReport) -> None:
        self.report = report
        super().__init__("Workflow preflight validation failed.")


class WorkflowNotFoundError(Exception):
    """Raised when a workflow does not exist or does not belong to the requesting user."""

    def __init__(self, workflow_id: UUID) -> None:
        self.workflow_id = workflow_id
        super().__init__(f"Workflow '{workflow_id}' not found.")


def _response_to_create_request(workflow: WorkflowResponse) -> WorkflowCreateRequest:
    return WorkflowCreateRequest(
        name=workflow.name,
        description=workflow.description,
        enabled=workflow.enabled,
        trigger=workflow.trigger,
        condition=workflow.condition,
        reactions=workflow.reactions,
    )


class WorkflowService:
    """Application service orchestrating workflow CRUD, preflight, dry-run, and execution."""

    def __init__(
        self,
        repository: IWorkflowRepository,
        log_sink: IExecutionLogSink,
        preflight: WorkflowPreflightService,
        runner: WorkflowRunner,
        *,
        broker: RedisWorkflowBroker | None = None,
        async_default: bool = False,
    ) -> None:
        self._repository = repository
        self._log_sink = log_sink
        self._preflight = preflight
        self._runner = runner
        self._broker = broker
        self._async_default = async_default

    async def preflight_draft(
        self,
        user_id: UUID,
        payload: WorkflowCreateRequest,
        *,
        verify_live: bool = True,
    ) -> PreflightReport:
        """Run preflight checks on an unsaved workflow draft."""
        return await self._preflight.run_preflight(
            user_id=user_id,
            workflow=payload,
            verify_live=verify_live,
        )

    async def list_workflows(self, user_id: UUID) -> list[WorkflowResponse]:
        """List all workflows owned by `user_id`."""
        return await self._repository.list_by_user(user_id)

    async def get_workflow(self, user_id: UUID, workflow_id: UUID) -> WorkflowResponse:
        """Return one workflow owned by `user_id`, or raise WorkflowNotFoundError."""
        workflow = await self._repository.get_by_id(user_id, workflow_id)
        if workflow is None:
            raise WorkflowNotFoundError(workflow_id)
        return workflow

    async def create_workflow(
        self,
        user_id: UUID,
        payload: WorkflowCreateRequest,
    ) -> WorkflowResponse:
        """Validate via preflight (live when enabled=True), normalize node IDs, and persist."""
        report = await self._preflight.run_preflight(
            user_id=user_id,
            workflow=payload,
            verify_live=payload.enabled,
        )
        if not report.ok:
            raise WorkflowPreflightFailedError(report)

        normalized = normalize_workflow_node_ids(payload)
        return await self._repository.create(user_id, normalized)

    async def update_workflow(
        self,
        user_id: UUID,
        workflow_id: UUID,
        payload: WorkflowUpdateRequest,
    ) -> WorkflowResponse:
        """Merge partial update, re-run preflight (live when merged is enabled), and persist."""
        existing = await self.get_workflow(user_id, workflow_id)
        merged_condition = (
            None
            if payload.clear_condition
            else (payload.condition if payload.condition is not None else existing.condition)
        )
        try:
            merged = WorkflowCreateRequest(
                name=payload.name if payload.name is not None else existing.name,
                description=(payload.description if payload.description is not None else existing.description),
                enabled=payload.enabled if payload.enabled is not None else existing.enabled,
                trigger=payload.trigger if payload.trigger is not None else existing.trigger,
                extra_triggers=(
                    payload.extra_triggers if payload.extra_triggers is not None else existing.extra_triggers
                ),
                condition=merged_condition,
                reactions=(payload.reactions if payload.reactions is not None else existing.reactions),
            )
        except ValidationError as exc:
            report = PreflightReport(
                ok=False,
                blocking_errors=[
                    WorkflowIssue(
                        code="INVALID_STRUCTURE",
                        layer="structure",
                        severity="error",
                        message=str(exc),
                        action_hint="fix_config",
                    )
                ],
                checks=[
                    PreflightCheck(
                        layer="structure",
                        name="workflow_structure",
                        ok=False,
                        detail="Merged workflow payload violates structural invariants.",
                    )
                ],
            )
            raise WorkflowPreflightFailedError(report) from exc

        report = await self._preflight.run_preflight(
            user_id=user_id,
            workflow=merged,
            verify_live=merged.enabled,
        )
        if not report.ok:
            raise WorkflowPreflightFailedError(report)

        normalized = normalize_workflow_node_ids(merged)
        updated = await self._repository.update(user_id, workflow_id, normalized)
        if updated is None:
            raise WorkflowNotFoundError(workflow_id)
        return updated

    async def delete_workflow(self, user_id: UUID, workflow_id: UUID) -> None:
        """Delete an owned workflow, or raise WorkflowNotFoundError."""
        deleted = await self._repository.delete(user_id, workflow_id)
        if not deleted:
            raise WorkflowNotFoundError(workflow_id)

    async def toggle_workflow(self, user_id: UUID, workflow_id: UUID) -> WorkflowResponse:
        """Toggle enabled state. Activation (False -> True) runs full live preflight."""
        existing = await self.get_workflow(user_id, workflow_id)
        target_enabled = not existing.enabled

        if target_enabled:
            spec = _response_to_create_request(existing).model_copy(update={"enabled": True})
            report = await self._preflight.run_preflight(
                user_id=user_id,
                workflow=spec,
                verify_live=True,
            )
            if not report.ok:
                raise WorkflowPreflightFailedError(report)

        updated = await self._repository.set_enabled(user_id, workflow_id, target_enabled)
        if updated is None:
            raise WorkflowNotFoundError(workflow_id)
        return updated

    async def preflight_workflow(
        self,
        user_id: UUID,
        workflow_id: UUID,
        *,
        verify_live: bool = True,
    ) -> PreflightReport:
        """Run preflight diagnostics on an existing persisted workflow."""
        existing = await self.get_workflow(user_id, workflow_id)
        spec = _response_to_create_request(existing)
        return await self._preflight.run_preflight(
            user_id=user_id,
            workflow=spec,
            verify_live=verify_live,
        )

    async def dry_run_workflow(
        self,
        user_id: UUID,
        workflow_id: UUID,
        payload: WorkflowDryRunRequest,
    ) -> WorkflowRunResponse:
        """Simulate a workflow without external connector calls or log persistence."""
        existing = await self.get_workflow(user_id, workflow_id)
        spec = _response_to_create_request(existing)
        return await self._runner.execute(
            area_id=existing.id,
            user_id=user_id,
            workflow=spec,
            trigger_payload=payload.trigger_payload,
            dry_run=True,
        )

    async def execute_workflow(
        self,
        user_id: UUID,
        workflow_id: UUID,
        payload: WorkflowExecuteRequest,
    ) -> WorkflowRunResponse:
        """Execute a workflow (async via Redis worker if enabled, else inline) and persist an execution log."""
        existing = await self.get_workflow(user_id, workflow_id)
        spec = _response_to_create_request(existing)
        started = time.monotonic()

        use_async = payload.async_mode if payload.async_mode is not None else self._async_default
        if use_async and self._broker is not None:
            log_id = await self._log_sink.record_run(
                area_id=existing.id,
                hook_id=None,
                status="pending",
                steps_count=0,
                trigger_payload=payload.trigger_payload,
                step_results=[],
                error_code=None,
                error_message=None,
                duration_ms=0,
                idempotency_key=payload.idempotency_key,
            )
            job = WorkflowJob(
                area_id=existing.id,
                user_id=user_id,
                hook_id=None,
                log_id=log_id,
                workflow=spec,
                trigger_payload=payload.trigger_payload,
                idempotency_key=payload.idempotency_key,
                resume_from_step=payload.resume_from_step,
                initial_context=payload.initial_context,
            )
            try:
                await self._broker.enqueue(job)
            except Exception as exc:
                elapsed_ms = int((time.monotonic() - started) * 1000)
                await self._log_sink.update_run(
                    log_id=log_id,
                    status="failed",
                    steps_count=0,
                    step_results=[],
                    error_code="INTERNAL_ERROR",
                    error_message=f"Failed to enqueue workflow job ({type(exc).__name__}).",
                    duration_ms=elapsed_ms,
                    idempotency_key=payload.idempotency_key,
                )
                raise
            return WorkflowRunResponse(
                area_id=existing.id,
                log_id=log_id,
                dry_run=False,
                status="pending",
                idempotency_key=payload.idempotency_key,
                steps_count=0,
                duration_ms=int((time.monotonic() - started) * 1000),
                executed_at=datetime.now(UTC),
            )

        result: WorkflowRunResponse | None = None
        unexpected_error: Exception | None = None

        try:
            result = await self._runner.execute(
                area_id=existing.id,
                user_id=user_id,
                workflow=spec,
                trigger_payload=payload.trigger_payload,
                dry_run=False,
                idempotency_key=payload.idempotency_key,
                resume_from_step=payload.resume_from_step,
                initial_context=payload.initial_context,
            )
        except Exception as exc:
            unexpected_error = exc
            raise
        finally:
            if result is not None:
                log_id = await self._log_sink.record_run(
                    area_id=existing.id,
                    hook_id=None,
                    status=result.status,
                    steps_count=result.steps_count,
                    trigger_payload=payload.trigger_payload,
                    step_results=[step.model_dump(mode="json") for step in result.step_results],
                    error_code=result.error_code,
                    error_message=result.error_message,
                    duration_ms=result.duration_ms,
                    idempotency_key=result.idempotency_key or payload.idempotency_key,
                )
                result = result.model_copy(update={"log_id": log_id})
            elif unexpected_error is not None:
                elapsed_ms = int((time.monotonic() - started) * 1000)
                await self._log_sink.record_run(
                    area_id=existing.id,
                    hook_id=None,
                    status="failed",
                    steps_count=0,
                    trigger_payload=payload.trigger_payload,
                    step_results=[],
                    error_code="INTERNAL_ERROR",
                    error_message=f"Unexpected execution error ({type(unexpected_error).__name__}).",
                    duration_ms=elapsed_ms,
                    idempotency_key=payload.idempotency_key,
                )

        return result

    async def list_logs(
        self,
        user_id: UUID,
        workflow_id: UUID,
        *,
        limit: int = 20,
        before_id: int | None = None,
    ) -> list[ExecutionLogResponse]:
        """Return paginated execution logs for an owned workflow."""
        logs = await self._repository.list_logs(
            user_id,
            workflow_id,
            limit=limit,
            before_id=before_id,
        )
        if logs is None:
            raise WorkflowNotFoundError(workflow_id)
        return logs
