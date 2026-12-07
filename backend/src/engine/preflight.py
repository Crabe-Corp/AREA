import asyncio
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID

import httpx

from src.clients.connectors import ConnectorClientError
from src.engine.catalog import SERVICE_DEFINITIONS, ServiceDefinition
from src.engine.policies import IConnectorGateway, ICredentialProvider, UserCredentialRecord
from src.engine.validator import normalize_workflow_node_ids, validate_workflow_detailed
from src.schemas.workflows import (
    PreflightCheck,
    PreflightReport,
    WorkflowCreateRequest,
    WorkflowIssue,
)

_STATIC_LAYERS: tuple[Literal["structure", "catalog", "interpolation"], ...] = (
    "structure",
    "catalog",
    "interpolation",
)


def _is_expired(expires_at: datetime) -> bool:
    """Return True if expires_at is at or before the current UTC timestamp."""
    target = expires_at if expires_at.tzinfo is not None else expires_at.replace(tzinfo=UTC)
    return target <= datetime.now(UTC)


def _collect_used_services(workflow: WorkflowCreateRequest) -> dict[str, str]:
    """Collect unique service names used across trigger and all reactions mapped to first node_id."""
    used: dict[str, str] = {}

    def _register(service_name: str, node_id: str) -> None:
        if service_name not in used:
            used[service_name] = node_id

    _register(workflow.trigger.service, "trigger")
    for idx, reaction in enumerate(workflow.reactions):
        _register(reaction.service, reaction.id or f"step_{idx + 1}")
    if workflow.condition is not None:
        for idx, reaction in enumerate(workflow.condition.then_reactions):
            _register(reaction.service, reaction.id or f"then_{idx + 1}")
        for idx, reaction in enumerate(workflow.condition.else_reactions):
            _register(reaction.service, reaction.id or f"else_{idx + 1}")
    return used


def _extract_granted_scopes(
    verify_res: dict[str, Any] | None,
    cred: UserCredentialRecord,
) -> set[str] | None:
    """Extract granted OAuth scopes from live connector verification or stored credential metadata."""
    if isinstance(verify_res, dict) and "scopes" in verify_res and verify_res["scopes"] is not None:
        raw = verify_res["scopes"]
        if isinstance(raw, str):
            return {scope.strip() for scope in raw.replace(",", " ").split() if scope.strip()}
        if isinstance(raw, (list, tuple, set, frozenset)):
            return {str(scope).strip() for scope in raw if str(scope).strip()}
    if cred.scopes:
        return {str(scope).strip() for scope in cred.scopes if str(scope).strip()}
    return None


class WorkflowPreflightService:
    """Multi-layer workflow preflight validator (static layers 1-3 + live health & credentials)."""

    def __init__(
        self,
        connector_gateway: IConnectorGateway,
        credential_provider: ICredentialProvider,
        service_definitions: dict[str, ServiceDefinition] = SERVICE_DEFINITIONS,
    ) -> None:
        self._connectors = connector_gateway
        self._credentials = credential_provider
        self._service_definitions = service_definitions

    async def _check_microservice_health(self, service_name: str) -> bool:
        try:
            return bool(await self._connectors.check_health(service_name))
        except (ConnectorClientError, httpx.HTTPError, OSError, TimeoutError, ValueError, RuntimeError):
            return False

    async def _run_health_layer(
        self,
        used_known_services: dict[str, str],
        blocking_errors: list[WorkflowIssue],
        checks: list[PreflightCheck],
    ) -> dict[str, bool]:
        """Layer 4: Verify connector microservice health in parallel (skip internal services)."""
        service_health: dict[str, bool] = {}
        micro_services: list[tuple[str, str]] = []

        for svc_name, first_node_id in used_known_services.items():
            svc_def = self._service_definitions[svc_name]
            if svc_def.execution_mode == "internal":
                service_health[svc_name] = True
                checks.append(
                    PreflightCheck(
                        layer="health",
                        name=f"health:{svc_name}",
                        ok=True,
                        detail="Internal engine service",
                    )
                )
            else:
                micro_services.append((svc_name, first_node_id))

        if not micro_services:
            return service_health

        results = await asyncio.gather(
            *(self._check_microservice_health(svc_name) for svc_name, _ in micro_services)
        )
        for (svc_name, first_node_id), is_healthy in zip(micro_services, results, strict=True):
            service_health[svc_name] = is_healthy
            if is_healthy:
                checks.append(
                    PreflightCheck(
                        layer="health",
                        name=f"health:{svc_name}",
                        ok=True,
                        detail="Connector microservice healthy",
                    )
                )
            else:
                checks.append(
                    PreflightCheck(
                        layer="health",
                        name=f"health:{svc_name}",
                        ok=False,
                        detail=f"Connector microservice '{svc_name}' is unavailable.",
                    )
                )
                blocking_errors.append(
                    WorkflowIssue(
                        code="SERVICE_UNAVAILABLE",
                        layer="health",
                        severity="error",
                        node_id=first_node_id,
                        service=svc_name,
                        message=f"Service '{svc_name}' connector microservice is currently unavailable.",
                        action_hint="retry_later",
                    )
                )

        return service_health

    async def _verify_single_credential(
        self,
        *,
        user_id: UUID,
        svc_name: str,
        first_node_id: str,
        svc_def: ServiceDefinition,
        is_healthy: bool,
    ) -> tuple[WorkflowIssue | None, PreflightCheck]:
        """Layer 5 check for a single auth-requiring service (never leaks token values)."""
        cred = await self._credentials.get_credentials(user_id, svc_name)
        check_name = f"credentials:{svc_name}"

        if cred is None:
            return (
                WorkflowIssue(
                    code="CREDENTIAL_MISSING",
                    layer="credentials",
                    severity="error",
                    node_id=first_node_id,
                    service=svc_name,
                    message=f"No connected account found for service '{svc_name}'.",
                    action_hint="connect_service",
                ),
                PreflightCheck(layer="credentials", name=check_name, ok=False, detail="Credentials missing"),
            )

        if cred.revoked_at is not None:
            return (
                WorkflowIssue(
                    code="CREDENTIAL_REVOKED",
                    layer="credentials",
                    severity="error",
                    node_id=first_node_id,
                    service=svc_name,
                    message=f"Credentials for service '{svc_name}' have been revoked.",
                    action_hint="reconnect_service",
                ),
                PreflightCheck(layer="credentials", name=check_name, ok=False, detail="Credentials revoked"),
            )

        if cred.expires_at is not None and _is_expired(cred.expires_at):
            return (
                WorkflowIssue(
                    code="CREDENTIAL_EXPIRED",
                    layer="credentials",
                    severity="error",
                    node_id=first_node_id,
                    service=svc_name,
                    message=f"Credentials for service '{svc_name}' have expired.",
                    action_hint="reconnect_service",
                ),
                PreflightCheck(layer="credentials", name=check_name, ok=False, detail="Credentials expired"),
            )

        if svc_def.execution_mode == "microservice" and not is_healthy:
            return (
                None,
                PreflightCheck(
                    layer="credentials",
                    name=check_name,
                    ok=False,
                    detail="Skipped live verification because service is unavailable",
                ),
            )

        try:
            verify_res = await self._connectors.verify_credentials(svc_name, cred.to_plain_dict())
        except ConnectorClientError as exc:
            if exc.status_code in (401, 403):
                return (
                    WorkflowIssue(
                        code="CREDENTIAL_INVALID",
                        layer="credentials",
                        severity="error",
                        node_id=first_node_id,
                        service=svc_name,
                        message=(
                            f"Credentials for service '{svc_name}' were rejected "
                            f"(HTTP {exc.status_code})."
                        ),
                        action_hint="reconnect_service",
                    ),
                    PreflightCheck(
                        layer="credentials",
                        name=check_name,
                        ok=False,
                        detail=f"Credential verification failed (HTTP {exc.status_code})",
                    ),
                )
            return (
                WorkflowIssue(
                    code="SERVICE_UNAVAILABLE",
                    layer="credentials",
                    severity="error",
                    node_id=first_node_id,
                    service=svc_name,
                    message=f"Could not verify credentials for service '{svc_name}' (HTTP {exc.status_code}).",
                    action_hint="retry_later",
                ),
                PreflightCheck(
                    layer="credentials",
                    name=check_name,
                    ok=False,
                    detail=f"Connector unavailable during verification (HTTP {exc.status_code})",
                ),
            )
        except (httpx.HTTPError, OSError, TimeoutError, ValueError, RuntimeError) as exc:
            status_code = getattr(exc, "status_code", None)
            if isinstance(status_code, int) and status_code in (401, 403):
                return (
                    WorkflowIssue(
                        code="CREDENTIAL_INVALID",
                        layer="credentials",
                        severity="error",
                        node_id=first_node_id,
                        service=svc_name,
                        message=(
                            f"Credentials for service '{svc_name}' were rejected "
                            f"(HTTP {status_code})."
                        ),
                        action_hint="reconnect_service",
                    ),
                    PreflightCheck(
                        layer="credentials",
                        name=check_name,
                        ok=False,
                        detail=f"Credential verification failed (HTTP {status_code})",
                    ),
                )
            return (
                WorkflowIssue(
                    code="SERVICE_UNAVAILABLE",
                    layer="credentials",
                    severity="error",
                    node_id=first_node_id,
                    service=svc_name,
                    message=f"Could not verify credentials for service '{svc_name}': connector unavailable.",
                    action_hint="retry_later",
                ),
                PreflightCheck(
                    layer="credentials",
                    name=check_name,
                    ok=False,
                    detail="Connector unavailable during verification",
                ),
            )

        if isinstance(verify_res, dict) and verify_res.get("valid") is False:
            return (
                WorkflowIssue(
                    code="CREDENTIAL_INVALID",
                    layer="credentials",
                    severity="error",
                    node_id=first_node_id,
                    service=svc_name,
                    message=f"Credentials for service '{svc_name}' are no longer valid.",
                    action_hint="reconnect_service",
                ),
                PreflightCheck(layer="credentials", name=check_name, ok=False, detail="Credentials invalid"),
            )

        if svc_def.required_scopes:
            granted_scopes = _extract_granted_scopes(verify_res, cred)
            if granted_scopes is not None:
                missing_scopes = sorted(svc_def.required_scopes - granted_scopes)
                if missing_scopes:
                    missing_str = ", ".join(missing_scopes)
                    return (
                        WorkflowIssue(
                            code="INSUFFICIENT_SCOPES",
                            layer="credentials",
                            severity="error",
                            node_id=first_node_id,
                            service=svc_name,
                            message=(
                                f"Credentials for service '{svc_name}' are missing required scopes: "
                                f"{missing_str}."
                            ),
                            action_hint="reconnect_service",
                        ),
                        PreflightCheck(
                            layer="credentials",
                            name=check_name,
                            ok=False,
                            detail=f"Missing required scopes: {missing_str}",
                        ),
                    )

        return (
            None,
            PreflightCheck(layer="credentials", name=check_name, ok=True, detail="Credentials verified"),
        )

    async def _run_credentials_layer(
        self,
        *,
        user_id: UUID,
        used_known_services: dict[str, str],
        service_health: dict[str, bool],
        blocking_errors: list[WorkflowIssue],
        checks: list[PreflightCheck],
    ) -> None:
        """Layer 5: Verify user credentials and OAuth scopes for auth-requiring services."""
        auth_targets: list[tuple[str, str, ServiceDefinition]] = []
        for svc_name, first_node_id in used_known_services.items():
            svc_def = self._service_definitions[svc_name]
            if svc_def.requires_auth:
                auth_targets.append((svc_name, first_node_id, svc_def))

        if not auth_targets:
            return

        results = await asyncio.gather(
            *(
                self._verify_single_credential(
                    user_id=user_id,
                    svc_name=svc_name,
                    first_node_id=first_node_id,
                    svc_def=svc_def,
                    is_healthy=service_health.get(svc_name, False),
                )
                for svc_name, first_node_id, svc_def in auth_targets
            )
        )
        for issue, check in results:
            checks.append(check)
            if issue is not None:
                blocking_errors.append(issue)

    async def run_preflight(
        self,
        *,
        user_id: UUID,
        workflow: WorkflowCreateRequest,
        verify_live: bool = True,
    ) -> PreflightReport:
        """Run full 6-layer preflight diagnostics and return a structured PreflightReport."""
        normalized = normalize_workflow_node_ids(workflow)

        static_errors, static_warnings = validate_workflow_detailed(
            normalized,
            self._service_definitions,
            strict_params=True,
        )
        blocking_errors: list[WorkflowIssue] = list(static_errors)
        warnings: list[WorkflowIssue] = list(static_warnings)
        checks: list[PreflightCheck] = []

        for layer in _STATIC_LAYERS:
            layer_errors = [issue for issue in static_errors if issue.layer == layer]
            is_ok = len(layer_errors) == 0
            detail = "OK" if is_ok else f"{len(layer_errors)} blocking issue(s)"
            checks.append(PreflightCheck(layer=layer, name=f"{layer}_validation", ok=is_ok, detail=detail))

        if verify_live:
            used_services = _collect_used_services(normalized)
            used_known_services = {
                svc_name: node_id
                for svc_name, node_id in used_services.items()
                if svc_name in self._service_definitions
            }
            service_health = await self._run_health_layer(used_known_services, blocking_errors, checks)
            await self._run_credentials_layer(
                user_id=user_id,
                used_known_services=used_known_services,
                service_health=service_health,
                blocking_errors=blocking_errors,
                checks=checks,
            )

        return PreflightReport(
            ok=len(blocking_errors) == 0,
            blocking_errors=blocking_errors,
            warnings=warnings,
            checks=checks,
        )
