from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.connectors import ConnectorClient, get_connector_client
from src.db.session import get_db
from src.dependencies.auth import get_credential_provider
from src.engine.policies import ICredentialProvider, IExecutionLogSink
from src.engine.runner import WorkflowRunner
from src.hooks.config import HookSettings, get_hook_settings
from src.hooks.crypto import WebhookSecretCipher
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.redis_client import get_redis_client
from src.hooks.webhook_service import WebhookError, WebhookIngestionService
from src.repositories.hook_repository import IHookRepository, PostgresHookRepository
from src.repositories.workflow_repository import PostgresWorkflowRepository
from src.schemas.common import ErrorResponse
from src.schemas.hooks import WebhookAckResponse

router = APIRouter(
    prefix="/api/v1/webhooks",
    tags=["Hooks & Webhooks"],
    responses={
        400: {"model": ErrorResponse, "description": "Malformed webhook delivery"},
        401: {"model": ErrorResponse, "description": "Invalid webhook HMAC signature"},
        404: {"model": ErrorResponse, "description": "Webhook hook not found"},
        413: {"model": ErrorResponse, "description": "Webhook payload too large"},
    },
)


async def get_webhook_hook_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> IHookRepository:
    """Return PostgreSQL hook repository for webhook ingestion."""
    return PostgresHookRepository(session)


async def get_webhook_log_sink(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> IExecutionLogSink:
    """Return PostgreSQL execution log sink for webhook-triggered runs."""
    return PostgresWorkflowRepository(session)


async def get_webhook_ingestion_service(
    repository: Annotated[IHookRepository, Depends(get_webhook_hook_repository)],
    log_sink: Annotated[IExecutionLogSink, Depends(get_webhook_log_sink)],
    connectors: Annotated[ConnectorClient, Depends(get_connector_client)],
    credentials: Annotated[ICredentialProvider, Depends(get_credential_provider)],
    settings: Annotated[HookSettings, Depends(get_hook_settings)],
) -> WebhookIngestionService:
    """Assemble WebhookIngestionService with deduplicator, HMAC cipher, and dispatcher."""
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
    cipher = WebhookSecretCipher(settings.effective_encryption_key_material)
    return WebhookIngestionService(
        hook_repository=repository,
        connector_gateway=connectors,
        deduplicator=deduplicator,
        dispatcher=dispatcher,
        cipher=cipher,
        max_body_bytes=settings.hooks_max_webhook_body_bytes,
    )


@router.post(
    "/github/{hook_id}",
    response_model=WebhookAckResponse,
    summary="Receive and verify an incoming GitHub webhook delivery (MVP-11 / MVP-12)",
)
async def receive_github_webhook(
    hook_id: UUID,
    request: Request,
    service: Annotated[WebhookIngestionService, Depends(get_webhook_ingestion_service)],
    x_hub_signature_256: Annotated[str | None, Header(alias="X-Hub-Signature-256")] = None,
    x_github_event: Annotated[str | None, Header(alias="X-GitHub-Event")] = None,
    x_github_delivery: Annotated[str | None, Header(alias="X-GitHub-Delivery")] = None,
) -> WebhookAckResponse:
    raw_body = await request.body()
    try:
        result = await service.ingest_github_webhook(
            hook_id=hook_id,
            raw_body=raw_body,
            signature_256=x_hub_signature_256,
            event_type=x_github_event,
            delivery_id=x_github_delivery,
        )
    except WebhookError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    return WebhookAckResponse(
        status=result.status,
        hook_id=result.hook_id,
        event_id=result.event_id,
        execution_log_id=result.execution_log_id,
        detail=result.detail,
    )
