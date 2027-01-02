import asyncio
import math
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import httpx

from src.ai.agent import current_tool_executor
from src.engine.catalog import SERVICE_DEFINITIONS, ServiceDefinition
from src.engine.condition import ConditionEvaluationError, evaluate_condition
from src.engine.interpolator import interpolate_config
from src.engine.policies import (
    DEFINITIVE_HTTP_STATUSES,
    TRANSIENT_HTTP_STATUSES,
    IConnectorGateway,
    ICredentialProvider,
    RetryPolicy,
    TimeoutPolicy,
    is_credential_expired,
    map_http_status_to_error_code,
    sanitize_and_cap,
)
from src.engine.validator import normalize_workflow_node_ids
from src.schemas.workflows import (
    ErrorCode,
    ReactionSpec,
    RunStatus,
    StepResultSchema,
    WorkflowCreateRequest,
    WorkflowRunResponse,
)


def _elapsed_ms(start_monotonic: float) -> int:
    return max(0, int((time.monotonic() - start_monotonic) * 1000))


def _scrub_secrets(text: str, secrets: Iterable[str]) -> str:
    """Ensure raw credential values never appear inside error messages or logs."""
    scrubbed = text
    for secret in secrets:
        if secret and len(secret) >= 4 and secret in scrubbed:
            scrubbed = scrubbed.replace(secret, "***")
    return scrubbed


def _scrub_value(value: Any, secrets: set[str]) -> Any:
    """Recursively scrub known raw secret strings from sanitized log structures."""
    if not secrets:
        return value
    if isinstance(value, str):
        return _scrub_secrets(value, secrets)
    if isinstance(value, dict):
        return {k: _scrub_value(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub_value(item, secrets) for item in value]
    return value


@dataclass
class _ExecutionState:
    """Mutable per-run execution accumulator preserved even if global run timeout fires."""

    context: dict[str, Any]
    step_results: list[StepResultSchema] = field(default_factory=list)
    seen_secrets: set[str] = field(default_factory=set)
    status: RunStatus = "success"
    error_code: ErrorCode | None = None
    error_message: str | None = None
    retry_after: float | None = None
    resume_from_step: str | None = None
    stopped: bool = False
    deferred: bool = False
    first_failure: StepResultSchema | None = None
    executed_reaction_count: int = 0

    def record_failure(self, step: StepResultSchema) -> None:
        if self.first_failure is None:
            self.first_failure = step


MAX_SUBWORKFLOW_DEPTH = 5


async def _default_enqueue_subworkflow(
    *,
    user_id: UUID,
    target_workflow_id: UUID,
    caller_payload: dict[str, Any],
) -> dict[str, Any]:
    """Load an owned target AREA from PostgreSQL (anti-IDOR) and enqueue it on Redis."""
    from sqlalchemy import select

    from src.db.models.workflows import Area
    from src.db.session import AsyncSessionLocal
    from src.engine.broker import RedisWorkflowBroker, WorkflowJob
    from src.hooks.redis_client import get_redis_client
    from src.schemas.workflows import ConditionSpec, ReactionSpec, TriggerSpec, WorkflowCreateRequest

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Area).where(Area.id == target_workflow_id, Area.user_id == user_id))
        area = result.scalar_one_or_none()
        if area is None:
            raise ValueError(f"Target workflow '{target_workflow_id}' not found for current user.")
        if not area.enabled:
            raise ValueError(f"Target workflow '{target_workflow_id}' is disabled.")

        target_wf = WorkflowCreateRequest(
            name=area.name,
            description=area.description or "",
            enabled=area.enabled,
            trigger=TriggerSpec.model_validate(area.trigger),
            condition=ConditionSpec.model_validate(area.condition) if area.condition is not None else None,
            reactions=[ReactionSpec.model_validate(item) for item in area.reactions],
        )

    broker = RedisWorkflowBroker(get_redis_client())
    job = WorkflowJob(
        area_id=target_workflow_id,
        user_id=user_id,
        workflow=target_wf,
        trigger_payload=caller_payload,
    )
    job_id = await broker.enqueue(job)
    return {"target_workflow_id": str(target_workflow_id), "job_id": job_id, "status": "queued"}


class WorkflowRunner:
    """Deterministic multi-node workflow execution engine with retries, timeouts, branching, and resume."""

    def __init__(
        self,
        connector_gateway: IConnectorGateway,
        credential_provider: ICredentialProvider,
        service_definitions: dict[str, ServiceDefinition] = SERVICE_DEFINITIONS,
        timeout_policy: TimeoutPolicy | None = None,
        retry_policy: RetryPolicy | None = None,
    ) -> None:
        self._connectors = connector_gateway
        self._credentials = credential_provider
        self._service_definitions = service_definitions
        self._explicit_timeout_policy = timeout_policy is not None
        self._timeout_policy = timeout_policy or TimeoutPolicy()
        self._retry_policy = retry_policy or RetryPolicy()

    def _build_initial_context(
        self,
        workflow: WorkflowCreateRequest,
        trigger_payload: dict[str, Any] | None,
        dry_run: bool,
        initial_context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        context: dict[str, Any] = dict(initial_context) if initial_context else {}

        if trigger_payload is not None and (trigger_payload or "trigger" not in context):
            context["trigger"] = dict(trigger_payload)
        elif "trigger" not in context:
            if dry_run:
                svc_def = self._service_definitions.get(workflow.trigger.service)
                act_def = svc_def.actions.get(workflow.trigger.action) if svc_def else None
                sample = dict(act_def.sample_payload) if (act_def and act_def.sample_payload) else {}
                context["trigger"] = sample
            else:
                context["trigger"] = {}
        return context

    def _step_timeout_for(self, node: ReactionSpec) -> float:
        if node.service == "ai" and self._timeout_policy.step_timeout_sec >= 1.0:
            return min(max(node.timeout_sec, 45.0), self._timeout_policy.run_timeout_sec)
        if self._explicit_timeout_policy:
            return min(node.timeout_sec, self._timeout_policy.step_timeout_sec)
        return node.timeout_sec

    def _sanitize_output(self, value: Any, secrets: set[str]) -> Any:
        return _scrub_value(sanitize_and_cap(value), secrets)

    async def _execute_reaction_node(
        self,
        *,
        user_id: UUID,
        node: ReactionSpec,
        dry_run: bool,
        state: _ExecutionState,
    ) -> StepResultSchema:
        step_id = node.id or "step"
        step_start = time.monotonic()

        try:
            resolved_config = interpolate_config(node.config, state.context)
        except ValueError as exc:
            return StepResultSchema(
                step_id=step_id,
                node_type="reaction",
                service=node.service,
                reaction=node.reaction,
                status="failed",
                resolved_config=self._sanitize_output(node.config, state.seen_secrets),
                error_code="INTERPOLATION_ERROR",
                error_message=_scrub_secrets(str(exc), state.seen_secrets),
                attempts=1,
                duration_ms=_elapsed_ms(step_start),
            )

        sanitized_config = self._sanitize_output(resolved_config, state.seen_secrets)

        if dry_run:
            svc_def = self._service_definitions.get(node.service)
            react_def = svc_def.reactions.get(node.reaction) if svc_def else None
            sample_output = (
                dict(react_def.sample_output) if (react_def and react_def.sample_output) else {"dry_run": True}
            )
            if node.service == "ai":
                raw_out = resolved_config.get("output_keys")
                inst_keys: list[str] = []
                if isinstance(raw_out, str):
                    inst_keys = [k.strip() for k in raw_out.split(",") if k.strip()]
                elif isinstance(raw_out, list):
                    inst_keys = [str(k).strip() for k in raw_out if str(k).strip()]
                for k in inst_keys:
                    sample_output[k] = f"[dry-run:{k}]"
                sample_output["dry_run"] = True
                sample_output["request_preview"] = {
                    "service": "ai",
                    "reaction": node.reaction,
                    "headers": {"Authorization": "***REDACTED***"},
                    "config": sanitized_config,
                }
            state.context[step_id] = sample_output
            state.executed_reaction_count += 1
            return StepResultSchema(
                step_id=step_id,
                node_type="reaction",
                service=node.service,
                reaction=node.reaction,
                status="success",
                resolved_config=sanitized_config,
                output=self._sanitize_output(sample_output, state.seen_secrets),
                attempts=1,
                duration_ms=_elapsed_ms(step_start),
            )

        svc_def = self._service_definitions.get(node.service)
        requires_auth = svc_def.requires_auth if svc_def is not None else True
        creds_plain: dict[str, Any] = {}

        if requires_auth:
            if node.credential_id is not None:
                cred = await self._credentials.get_credentials(user_id, node.service, credential_id=node.credential_id)
            else:
                cred = await self._credentials.get_credentials(user_id, node.service)
            if cred is None:
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="CREDENTIAL_MISSING",
                    error_message=f"No credentials configured for service '{node.service}'.",
                    attempts=1,
                    duration_ms=_elapsed_ms(step_start),
                )
            if cred.revoked_at is not None:
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="CREDENTIAL_REVOKED",
                    error_message=f"Credentials for service '{node.service}' have been revoked.",
                    attempts=1,
                    duration_ms=_elapsed_ms(step_start),
                )
            if cred.expires_at is not None and is_credential_expired(cred.expires_at):
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="CREDENTIAL_EXPIRED",
                    error_message=f"Credentials for service '{node.service}' have expired.",
                    attempts=1,
                    duration_ms=_elapsed_ms(step_start),
                )
            creds_plain = cred.to_plain_dict()
            _non_secret_cred_keys = frozenset(
                {"provider", "model", "base_url", "username", "host", "port", "database", "sslmode"}
            )
            for secret_key, secret_val in creds_plain.items():
                if secret_key not in _non_secret_cred_keys and isinstance(secret_val, str) and secret_val:
                    state.seen_secrets.add(secret_val)
            creds_plain["_user_id"] = str(user_id)

        if node.service == "subworkflow" and node.reaction == "execute_workflow":
            raw_target = str(resolved_config.get("workflow_id") or "").strip()
            try:
                target_uuid = UUID(raw_target)
            except ValueError:
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="INVALID_PARAM_FORMAT",
                    error_message=f"Invalid target workflow_id '{raw_target}'.",
                    attempts=1,
                    duration_ms=_elapsed_ms(step_start),
                )

            current_depth = int((state.context.get("trigger") or {}).get("depth") or 0)
            if current_depth >= MAX_SUBWORKFLOW_DEPTH:
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="EXECUTION_ERROR",
                    error_message=f"Max sub-workflow recursion depth ({MAX_SUBWORKFLOW_DEPTH}) exceeded.",
                    attempts=1,
                    duration_ms=_elapsed_ms(step_start),
                )

            next_depth = current_depth + 1
            sub_payload = {
                "caller_workflow_id": str(state.context.get("_area_id", "")),
                "payload": resolved_config.get("payload", {}),
                "depth": next_depth,
                "triggered_at": datetime.now(UTC).isoformat(),
            }
            try:
                out = await _default_enqueue_subworkflow(
                    user_id=user_id,
                    target_workflow_id=target_uuid,
                    caller_payload=sub_payload,
                )
            except (ValueError, OSError, RuntimeError) as exc:
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="EXECUTION_ERROR",
                    error_message=str(exc),
                    attempts=1,
                    duration_ms=_elapsed_ms(step_start),
                )
            out["depth"] = next_depth
            return StepResultSchema(
                step_id=step_id,
                node_type="reaction",
                service=node.service,
                reaction=node.reaction,
                status="success",
                resolved_config=sanitized_config,
                output=self._sanitize_output(out, state.seen_secrets),
                attempts=1,
                duration_ms=_elapsed_ms(step_start),
            )

        effective_timeout = self._step_timeout_for(node)
        max_attempts = 1 + node.max_retries

        for attempt in range(1, max_attempts + 1):
            tool_ctx_token = None
            try:
                if node.service == "ai" and node.reaction == "agent":

                    async def _execute_agent_tool(
                        tool_service: str,
                        tool_reaction: str,
                        tool_credential_id: str | None,
                        tool_config: dict[str, Any],
                        tool_timeout: float,
                    ) -> dict[str, Any]:
                        tool_svc_def = self._service_definitions.get(tool_service)
                        tool_creds_plain: dict[str, Any] = {}
                        if tool_svc_def is None or tool_svc_def.requires_auth:
                            if tool_credential_id:
                                try:
                                    cred_uuid = UUID(tool_credential_id)
                                except ValueError as exc:
                                    raise ValueError(
                                        f"Invalid credential_id '{tool_credential_id}' for tool '{tool_service}'."
                                    ) from exc
                                tool_cred = await self._credentials.get_credentials(
                                    user_id,
                                    tool_service,
                                    credential_id=cred_uuid,
                                )
                            else:
                                tool_cred = await self._credentials.get_credentials(user_id, tool_service)
                            if tool_cred is None:
                                raise RuntimeError(f"No credentials configured for tool service '{tool_service}'.")
                            if tool_cred.revoked_at is not None:
                                raise RuntimeError(f"Credentials for tool service '{tool_service}' have been revoked.")
                            if tool_cred.expires_at is not None and is_credential_expired(tool_cred.expires_at):
                                raise RuntimeError(f"Credentials for tool service '{tool_service}' have expired.")
                            tool_creds_plain = tool_cred.to_plain_dict()
                            for sv in tool_creds_plain.values():
                                if isinstance(sv, str) and sv:
                                    state.seen_secrets.add(sv)
                            tool_creds_plain["_user_id"] = str(user_id)
                        return await self._connectors.execute_reaction(
                            tool_service,
                            tool_reaction,
                            tool_creds_plain,
                            tool_config,
                            timeout_sec=tool_timeout,
                        )

                    tool_ctx_token = current_tool_executor.set(_execute_agent_tool)

                raw_output = await asyncio.wait_for(
                    self._connectors.execute_reaction(
                        node.service,
                        node.reaction,
                        creds_plain,
                        resolved_config,
                        timeout_sec=effective_timeout,
                    ),
                    timeout=effective_timeout,
                )
            except (TimeoutError, httpx.TimeoutException):
                if attempt < max_attempts:
                    await asyncio.sleep(self._retry_policy.compute_backoff(attempt))
                    continue
                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="STEP_TIMEOUT",
                    error_message=f"Step '{step_id}' timed out after {effective_timeout}s ({attempt} attempt(s)).",
                    attempts=attempt,
                    duration_ms=_elapsed_ms(step_start),
                )
            except Exception as exc:  # noqa: BLE001 — isolate arbitrary connector failures per step
                status_code = getattr(exc, "status_code", None)
                raw_retry_after = getattr(exc, "retry_after", None)
                retry_after = (
                    float(raw_retry_after)
                    if (
                        not isinstance(raw_retry_after, bool)
                        and isinstance(raw_retry_after, (int, float))
                        and math.isfinite(raw_retry_after)
                    )
                    else None
                )

                if isinstance(status_code, int):
                    if (
                        status_code == 429
                        and retry_after is not None
                        and retry_after > self._retry_policy.max_inline_wait_sec
                    ):
                        return StepResultSchema(
                            step_id=step_id,
                            node_type="reaction",
                            service=node.service,
                            reaction=node.reaction,
                            status="deferred",
                            resolved_config=sanitized_config,
                            error_code="UPSTREAM_RATE_LIMITED",
                            error_message=(
                                f"Service '{node.service}' rate-limited step '{step_id}' (Retry-After: {retry_after}s)."
                            ),
                            attempts=attempt,
                            retry_after=retry_after,
                            duration_ms=_elapsed_ms(step_start),
                        )

                    if status_code in DEFINITIVE_HTTP_STATUSES:
                        detail = _scrub_secrets(str(getattr(exc, "detail", str(exc))), state.seen_secrets)
                        return StepResultSchema(
                            step_id=step_id,
                            node_type="reaction",
                            service=node.service,
                            reaction=node.reaction,
                            status="failed",
                            resolved_config=sanitized_config,
                            error_code=map_http_status_to_error_code(status_code),
                            error_message=detail,
                            attempts=attempt,
                            retry_after=retry_after,
                            duration_ms=_elapsed_ms(step_start),
                        )

                    if status_code in TRANSIENT_HTTP_STATUSES and attempt < max_attempts:
                        if status_code == 429 and retry_after is not None:
                            wait = min(max(0.0, retry_after), self._retry_policy.max_inline_wait_sec)
                        else:
                            wait = self._retry_policy.compute_backoff(attempt)
                        await asyncio.sleep(wait)
                        continue

                    detail = _scrub_secrets(str(getattr(exc, "detail", str(exc))), state.seen_secrets)
                    return StepResultSchema(
                        step_id=step_id,
                        node_type="reaction",
                        service=node.service,
                        reaction=node.reaction,
                        status="failed",
                        resolved_config=sanitized_config,
                        error_code=map_http_status_to_error_code(status_code),
                        error_message=detail,
                        attempts=attempt,
                        retry_after=retry_after,
                        duration_ms=_elapsed_ms(step_start),
                    )

                if isinstance(exc, (httpx.HTTPError, OSError)):
                    if attempt < max_attempts:
                        await asyncio.sleep(self._retry_policy.compute_backoff(attempt))
                        continue
                    return StepResultSchema(
                        step_id=step_id,
                        node_type="reaction",
                        service=node.service,
                        reaction=node.reaction,
                        status="failed",
                        resolved_config=sanitized_config,
                        error_code="SERVICE_UNAVAILABLE",
                        error_message=_scrub_secrets(str(exc), state.seen_secrets),
                        attempts=attempt,
                        duration_ms=_elapsed_ms(step_start),
                    )

                return StepResultSchema(
                    step_id=step_id,
                    node_type="reaction",
                    service=node.service,
                    reaction=node.reaction,
                    status="failed",
                    resolved_config=sanitized_config,
                    error_code="INTERNAL_ERROR",
                    error_message=_scrub_secrets(str(exc), state.seen_secrets),
                    attempts=attempt,
                    duration_ms=_elapsed_ms(step_start),
                )
            finally:
                if tool_ctx_token is not None:
                    current_tool_executor.reset(tool_ctx_token)

            if isinstance(raw_output, dict):
                nested = raw_output.get("output")
                output = nested if isinstance(nested, dict) and "status" in raw_output else raw_output
            else:
                output = {"result": raw_output}
            state.context[step_id] = output
            state.executed_reaction_count += 1
            return StepResultSchema(
                step_id=step_id,
                node_type="reaction",
                service=node.service,
                reaction=node.reaction,
                status="success",
                resolved_config=sanitized_config,
                output=self._sanitize_output(output, state.seen_secrets),
                attempts=attempt,
                duration_ms=_elapsed_ms(step_start),
            )

        return StepResultSchema(
            step_id=step_id,
            node_type="reaction",
            service=node.service,
            reaction=node.reaction,
            status="failed",
            resolved_config=sanitized_config,
            error_code="INTERNAL_ERROR",
            error_message=f"Step '{step_id}' terminated without outcome.",
            attempts=max_attempts,
            duration_ms=_elapsed_ms(step_start),
        )

    def _append_skipped_steps(self, reactions: list[ReactionSpec], state: _ExecutionState) -> None:
        for rem in reactions:
            state.step_results.append(
                StepResultSchema(
                    step_id=rem.id or "step",
                    node_type="reaction",
                    service=rem.service,
                    reaction=rem.reaction,
                    status="skipped",
                    attempts=0,
                    duration_ms=0,
                )
            )

    async def _execute_reaction_sequence(
        self,
        reactions: list[ReactionSpec],
        *,
        user_id: UUID,
        dry_run: bool,
        state: _ExecutionState,
        start_at_step: str | None = None,
    ) -> None:
        started = start_at_step is None
        for idx, node in enumerate(reactions):
            node_id = node.id or "step"
            if not started:
                if node_id == start_at_step:
                    started = True
                else:
                    continue

            result = await self._execute_reaction_node(
                user_id=user_id,
                node=node,
                dry_run=dry_run,
                state=state,
            )
            state.step_results.append(result)

            if result.status == "deferred":
                state.deferred = True
                state.status = "deferred"
                state.error_code = result.error_code or "UPSTREAM_RATE_LIMITED"
                state.error_message = result.error_message
                state.retry_after = result.retry_after
                state.resume_from_step = node_id
                return

            if result.status == "failed":
                state.record_failure(result)
                if node.on_error == "stop":
                    self._append_skipped_steps(reactions[idx + 1 :], state)
                    state.stopped = True
                    return

    def _evaluate_condition_step(
        self,
        workflow: WorkflowCreateRequest,
        state: _ExecutionState,
    ) -> bool | None:
        assert workflow.condition is not None
        cond_start = time.monotonic()
        try:
            outcome = evaluate_condition(workflow.condition, state.context)
        except ConditionEvaluationError as exc:
            cond_step = StepResultSchema(
                step_id="condition",
                node_type="condition",
                status="failed",
                error_code="CONDITION_ERROR",
                error_message=_scrub_secrets(str(exc), state.seen_secrets),
                attempts=1,
                duration_ms=_elapsed_ms(cond_start),
            )
            state.step_results.append(cond_step)
            state.record_failure(cond_step)
            state.stopped = True
            return None

        state.step_results.append(
            StepResultSchema(
                step_id="condition",
                node_type="condition",
                status="success",
                output=self._sanitize_output(
                    {
                        "matched": outcome.matched,
                        "field": outcome.field,
                        "operator": outcome.operator,
                        "actual_value": outcome.actual_value,
                        "expected_value": outcome.expected_value,
                    },
                    state.seen_secrets,
                ),
                attempts=1,
                duration_ms=_elapsed_ms(cond_start),
            )
        )
        return outcome.matched

    async def _run_pipeline(
        self,
        *,
        user_id: UUID,
        workflow: WorkflowCreateRequest,
        dry_run: bool,
        resume_from_step: str | None,
        state: _ExecutionState,
    ) -> None:
        condition = workflow.condition
        has_branches = condition is not None and bool(condition.then_reactions or condition.else_reactions)

        linear_ids = {r.id for r in workflow.reactions if r.id is not None}
        then_ids = {r.id for r in condition.then_reactions if r.id is not None} if condition else set()
        else_ids = {r.id for r in condition.else_reactions if r.id is not None} if condition else set()

        if resume_from_step is not None:
            valid_targets = linear_ids | then_ids | else_ids
            if condition is not None:
                valid_targets.add("condition")
            if resume_from_step not in valid_targets:
                state.status = "failed"
                state.error_code = "INVALID_STRUCTURE"
                state.error_message = f"Unknown resume_from_step '{resume_from_step}'."
                state.stopped = True
                return

        # Backward-compatible flat mode: condition with no then/else gates linear reactions
        if condition is not None and not has_branches:
            if resume_from_step is None or resume_from_step == "condition":
                matched = self._evaluate_condition_step(workflow, state)
                if matched is None:
                    return
                if not matched:
                    self._append_skipped_steps(workflow.reactions, state)
                    state.status = "skipped"
                    return
                await self._execute_reaction_sequence(
                    workflow.reactions,
                    user_id=user_id,
                    dry_run=dry_run,
                    state=state,
                )
            else:
                await self._execute_reaction_sequence(
                    workflow.reactions,
                    user_id=user_id,
                    dry_run=dry_run,
                    state=state,
                    start_at_step=resume_from_step,
                )
            return

        if resume_from_step is not None and condition is not None and resume_from_step in then_ids:
            await self._execute_reaction_sequence(
                condition.then_reactions,
                user_id=user_id,
                dry_run=dry_run,
                state=state,
                start_at_step=resume_from_step,
            )
            return

        if resume_from_step is not None and condition is not None and resume_from_step in else_ids:
            await self._execute_reaction_sequence(
                condition.else_reactions,
                user_id=user_id,
                dry_run=dry_run,
                state=state,
                start_at_step=resume_from_step,
            )
            return

        if resume_from_step != "condition" and workflow.reactions:
            await self._execute_reaction_sequence(
                workflow.reactions,
                user_id=user_id,
                dry_run=dry_run,
                state=state,
                start_at_step=resume_from_step if resume_from_step in linear_ids else None,
            )
            if state.deferred or state.stopped:
                return

        if condition is not None:
            matched = self._evaluate_condition_step(workflow, state)
            if matched is None:
                return
            branch_reactions = condition.then_reactions if matched else condition.else_reactions
            if branch_reactions:
                await self._execute_reaction_sequence(
                    branch_reactions,
                    user_id=user_id,
                    dry_run=dry_run,
                    state=state,
                )
            elif state.executed_reaction_count == 0 and state.first_failure is None:
                state.status = "skipped"

    async def execute(
        self,
        *,
        area_id: UUID,
        user_id: UUID,
        workflow: WorkflowCreateRequest,
        trigger_payload: dict[str, Any] | None = None,
        dry_run: bool = False,
        idempotency_key: str | None = None,
        resume_from_step: str | None = None,
        initial_context: dict[str, Any] | None = None,
    ) -> WorkflowRunResponse:
        """Execute a normalized workflow end-to-end under double timeout and retry budgets."""
        run_start = time.monotonic()
        executed_at = datetime.now(UTC)

        normalized = normalize_workflow_node_ids(workflow)
        context = self._build_initial_context(normalized, trigger_payload, dry_run, initial_context)
        state = _ExecutionState(context=context)

        try:
            await asyncio.wait_for(
                self._run_pipeline(
                    user_id=user_id,
                    workflow=normalized,
                    dry_run=dry_run,
                    resume_from_step=resume_from_step,
                    state=state,
                ),
                timeout=self._timeout_policy.run_timeout_sec,
            )
        except TimeoutError:
            state.status = "failed"
            state.error_code = "RUN_TIMEOUT"
            state.error_message = f"Workflow run exceeded global timeout of {self._timeout_policy.run_timeout_sec}s."
        else:
            if state.deferred:
                state.status = "deferred"
            elif state.first_failure is not None:
                state.status = "failed"
                state.error_code = state.first_failure.error_code
                state.error_message = state.first_failure.error_message

        sanitized_context = self._sanitize_output(state.context, state.seen_secrets)
        safe_error_message = (
            _scrub_secrets(state.error_message, state.seen_secrets) if state.error_message is not None else None
        )

        return WorkflowRunResponse(
            area_id=area_id,
            dry_run=dry_run,
            status=state.status,
            idempotency_key=idempotency_key,
            steps_count=len(state.step_results),
            step_results=state.step_results,
            context=sanitized_context,
            error_code=state.error_code,
            error_message=safe_error_message,
            retry_after=state.retry_after,
            resume_from_step=state.resume_from_step,
            duration_ms=_elapsed_ms(run_start),
            executed_at=executed_at,
        )
