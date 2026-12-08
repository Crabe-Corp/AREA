from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.connectors import ConnectorClient, get_connector_client
from src.db.session import get_db
from src.dependencies.auth import get_credential_provider, get_current_user_id
from src.engine.policies import ICredentialProvider, IExecutionLogSink
from src.engine.runner import WorkflowRunner
from src.hooks.config import HookSettings, get_hook_settings
from src.hooks.crypto import WebhookCipherNotConfiguredError, WebhookSecretCipher
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.lock import RedisHookLock
from src.hooks.poller import HookPoller
from src.hooks.redis_client import get_redis_client
from src.repositories.hook_repository import IHookRepository, PostgresHookRepository
from src.repositories.workflow_repository import PostgresWorkflowRepository
from src.schemas.common import ErrorResponse
from src.schemas.hooks import (
    HookPollNowResponse,
    HookResponse,
    HookUpdateRequest,
    WebhookSecretRotateResponse,
)
from src.services.hook_service import (
    HookConfigurationError,
    HookNotFoundError,
    HookService,
)

router = APIRouter(
    prefix="/api/v1/workflows",
    tags=["Hooks & Webhooks"],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Workflow hook not found"},
        422: {"model": ErrorResponse, "description": "Incompatible hook configuration"},
    },
)


async def get_hook_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> IHookRepository:
    """Return PostgreSQL hook repository for the active request session."""
    return PostgresHookRepository(session)


async def get_hook_log_sink(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> IExecutionLogSink:
    """Return PostgreSQL execution log sink for hook dispatches."""
    return PostgresWorkflowRepository(session)


async def get_hook_service(
    repository: Annotated[IHookRepository, Depends(get_hook_repository)],
    log_sink: Annotated[IExecutionLogSink, Depends(get_hook_log_sink)],
    connectors: Annotated[ConnectorClient, Depends(get_connector_client)],
    credentials: Annotated[ICredentialProvider, Depends(get_credential_provider)],
    settings: Annotated[HookSettings, Depends(get_hook_settings)],
) -> HookService:
    """Assemble HookService with repository, poller, deduplicator, and secret cipher."""
    redis_client = get_redis_client(settings)
    deduplicator = HybridEventDeduplicator(
        event_store=repository,
        redis_client=redis_client,
        ttl_sec=settings.hooks_dedup_ttl_sec,
    )
    runner = WorkflowRunner(
        connector_gateway=connectors,
        credential_provider=credentials,
    )
    dispatcher = InlineWorkflowDispatcher(runner=runner, log_sink=log_sink)
    poller = HookPoller(
        hook_repository=repository,
        connector_gateway=connectors,
        credential_provider=credentials,
        deduplicator=deduplicator,
        dispatcher=dispatcher,
        hook_lock=RedisHookLock(redis_client, lease_sec=settings.hooks_lock_ttl_sec),
        max_backoff_sec=settings.hooks_max_backoff_sec,
    )
    cipher = WebhookSecretCipher(settings.effective_encryption_key_material)
    return HookService(
        repository=repository,
        poller=poller,
        cipher=cipher,
        public_base_url=settings.hooks_public_base_url,
    )


@router.get(
    "/{workflow_id}/hook",
    response_model=HookResponse,
    summary="Inspect a workflow's autonomous trigger hook (MVP-11)",
)
async def get_workflow_hook(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[HookService, Depends(get_hook_service)],
) -> HookResponse:
    try:
        return await service.get_hook(user_id, workflow_id)
    except HookNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch(
    "/{workflow_id}/hook",
    response_model=HookResponse,
    summary="Configure hook trigger type, poll interval, or enabled flag (MVP-11)",
)
async def update_workflow_hook(
    workflow_id: UUID,
    payload: HookUpdateRequest,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[HookService, Depends(get_hook_service)],
) -> HookResponse:
    try:
        return await service.update_hook(user_id, workflow_id, payload)
    except HookNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except HookConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post(
    "/{workflow_id}/hook/rotate-secret",
    response_model=WebhookSecretRotateResponse,
    summary="Generate and store an AES-256-GCM encrypted webhook secret (MVP-11)",
)
async def rotate_workflow_hook_secret(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[HookService, Depends(get_hook_service)],
) -> WebhookSecretRotateResponse:
    try:
        return await service.rotate_webhook_secret(user_id, workflow_id)
    except HookNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except HookConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    except WebhookCipherNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post(
    "/{workflow_id}/hook/poll-now",
    response_model=HookPollNowResponse,
    summary="Trigger an immediate polling cycle for a workflow hook (MVP-11)",
)
async def poll_workflow_hook_now(
    workflow_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[HookService, Depends(get_hook_service)],
) -> HookPollNowResponse:
    try:
        return await service.poll_now(user_id, workflow_id)
    except HookNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except HookConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
