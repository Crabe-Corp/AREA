from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.connectors import ConnectorClient, get_connector_client
from src.db.session import get_db
from src.dependencies.auth import get_credential_provider, get_current_user_id
from src.engine.broker import RedisWorkflowBroker
from src.engine.policies import ICredentialProvider, IExecutionLogSink
from src.engine.preflight import WorkflowPreflightService
from src.engine.runner import WorkflowRunner
from src.hooks.config import get_hook_settings
from src.hooks.redis_client import get_redis_client
from src.repositories.workflow_repository import IWorkflowRepository, PostgresWorkflowRepository
from src.schemas.common import ErrorResponse, MessageResponse
from src.schemas.workflows import (
    ExecutionLogResponse,
    PreflightReport,
    WorkflowCreateRequest,
    WorkflowDryRunRequest,
    WorkflowExecuteRequest,
    WorkflowResponse,
    WorkflowRunResponse,
    WorkflowUpdateRequest,
)
from src.services.workflow_service import (
    WorkflowNotFoundError,
    WorkflowPreflightFailedError,
    WorkflowService,
)
from src.worker_config import get_worker_settings

router = APIRouter(
    prefix="/api/v1/workflows",
    tags=["Workflows (AREAs)"],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Workflow not found"},
        422: {"model": PreflightReport, "description": "Workflow validation or preflight failed"},
    },
)


class WorkflowStoreProtocol(IWorkflowRepository, IExecutionLogSink, Protocol):
    """Combined repository and log-sink protocol for FastAPI DI."""


async def get_workflow_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> WorkflowStoreProtocol:
    """Return the PostgreSQL workflow repository for the current request session."""
    return PostgresWorkflowRepository(session)


async def get_workflow_service(
    repository: Annotated[WorkflowStoreProtocol, Depends(get_workflow_repository)],
    connectors: Annotated[ConnectorClient, Depends(get_connector_client)],
    credentials: Annotated[ICredentialProvider, Depends(get_credential_provider)],
) -> WorkflowService:
    """Assemble WorkflowService with repository, connector gateway, credential provider, and optional Redis broker."""
    worker_settings = get_worker_settings()
    preflight = WorkflowPreflightService(
        connector_gateway=connectors,
        credential_provider=credentials,
    )
    runner = WorkflowRunner(
        connector_gateway=connectors,
        credential_provider=credentials,
        timeout_policy=worker_settings.to_timeout_policy(),
        retry_policy=worker_settings.to_retry_policy(),
    )
    redis_client = get_redis_client(get_hook_settings())
    broker = RedisWorkflowBroker(redis_client, worker_settings) if redis_client is not None else None
    return WorkflowService(
        repository=repository,
        log_sink=repository,
        preflight=preflight,
        runner=runner,
        broker=broker,
        async_default=worker_settings.worker_async_api_default,
    )


def _preflight_failed_response(exc: WorkflowPreflightFailedError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=exc.report.model_dump(mode="json"),
    )


def _not_found_exception(exc: WorkflowNotFoundError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=str(exc),
    )


@router.get(
    "",
    response_model=list[WorkflowResponse],
    summary="List user workflows (MVP-04)",
)
async def list_workflows(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
) -> list[WorkflowResponse]:
    return await service.list_workflows(user_id)


@router.post(
    "",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create and validate a new AREA workflow (MVP-04 / MVP-10)",
)
async def create_workflow(
    payload: WorkflowCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
) -> WorkflowResponse | JSONResponse:
    try:
        return await service.create_workflow(user_id, payload)
    except WorkflowPreflightFailedError as exc:
        return _preflight_failed_response(exc)


@router.post(
    "/preflight",
    response_model=PreflightReport,
    summary="Run preflight diagnostics on a workflow draft before saving",
)
async def preflight_workflow_draft(
    payload: WorkflowCreateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    verify_live: Annotated[bool, Query()] = True,
) -> PreflightReport:
    return await service.preflight_draft(user_id, payload, verify_live=verify_live)


@router.get(
    "/{workflow_id}",
    response_model=WorkflowResponse,
    summary="Get workflow details",
)
async def get_workflow(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
) -> WorkflowResponse:
    try:
        return await service.get_workflow(user_id, workflow_id)
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc


@router.patch(
    "/{workflow_id}",
    response_model=WorkflowResponse,
    summary="Update a workflow",
)
async def update_workflow(
    workflow_id: UUID,
    payload: WorkflowUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
) -> WorkflowResponse | JSONResponse:
    try:
        return await service.update_workflow(user_id, workflow_id, payload)
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc
    except WorkflowPreflightFailedError as exc:
        return _preflight_failed_response(exc)


@router.delete(
    "/{workflow_id}",
    response_model=MessageResponse,
    summary="Delete a workflow",
)
async def delete_workflow(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
) -> MessageResponse:
    try:
        await service.delete_workflow(user_id, workflow_id)
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc
    return MessageResponse(message=f"Workflow '{workflow_id}' deleted.")


@router.post(
    "/{workflow_id}/toggle",
    response_model=WorkflowResponse,
    summary="Enable or disable a workflow (MVP-19)",
)
async def toggle_workflow(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
) -> WorkflowResponse | JSONResponse:
    try:
        return await service.toggle_workflow(user_id, workflow_id)
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc
    except WorkflowPreflightFailedError as exc:
        return _preflight_failed_response(exc)


@router.post(
    "/{workflow_id}/preflight",
    response_model=PreflightReport,
    summary="Run preflight diagnostics on a persisted workflow",
)
async def preflight_workflow(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    verify_live: Annotated[bool, Query()] = True,
) -> PreflightReport:
    try:
        return await service.preflight_workflow(user_id, workflow_id, verify_live=verify_live)
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc


@router.post(
    "/{workflow_id}/dry-run",
    response_model=WorkflowRunResponse,
    summary="Simulate a workflow run without external connector calls or log persistence",
)
async def dry_run_workflow(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    payload: WorkflowDryRunRequest | None = None,
) -> WorkflowRunResponse:
    try:
        return await service.dry_run_workflow(
            user_id,
            workflow_id,
            payload or WorkflowDryRunRequest(),
        )
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc


@router.post(
    "/{workflow_id}/execute",
    response_model=WorkflowRunResponse,
    summary="Execute a workflow and persist its execution log",
)
async def execute_workflow(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    payload: WorkflowExecuteRequest | None = None,
) -> WorkflowRunResponse:
    try:
        return await service.execute_workflow(
            user_id,
            workflow_id,
            payload or WorkflowExecuteRequest(),
        )
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc


@router.get(
    "/{workflow_id}/logs",
    response_model=list[ExecutionLogResponse],
    summary="Get execution logs for a workflow (MVP-17 / MVP-19)",
)
async def get_workflow_logs(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[WorkflowService, Depends(get_workflow_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    before_id: Annotated[int | None, Query(ge=1)] = None,
) -> list[ExecutionLogResponse]:
    try:
        return await service.list_logs(
            user_id,
            workflow_id,
            limit=limit,
            before_id=before_id,
        )
    except WorkflowNotFoundError as exc:
        raise _not_found_exception(exc) from exc
