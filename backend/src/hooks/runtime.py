from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.connectors import ConnectorClient
from src.db.session import get_db
from src.engine.policies import ICredentialProvider, IExecutionLogSink
from src.engine.runner import WorkflowRunner
from src.hooks.config import HookSettings
from src.hooks.crypto import WebhookSecretCipher
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.redis_client import get_redis_client
from src.repositories.hook_repository import IHookRepository, PostgresHookRepository
from src.repositories.workflow_repository import PostgresWorkflowRepository


@dataclass(frozen=True)
class HookPipelineComponents:
    """Shared deduplicator, dispatcher, cipher, and Redis handle for hooks and webhooks."""

    redis_client: Any | None
    deduplicator: HybridEventDeduplicator
    dispatcher: InlineWorkflowDispatcher
    cipher: WebhookSecretCipher


async def get_hook_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> IHookRepository:
    """Return PostgreSQL hook repository for the active request session."""
    return PostgresHookRepository(session)


async def get_hook_log_sink(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> IExecutionLogSink:
    """Return PostgreSQL execution log sink for hook/webhook dispatches."""
    return PostgresWorkflowRepository(session)


def build_hook_pipeline(
    *,
    repository: IHookRepository,
    log_sink: IExecutionLogSink,
    connectors: ConnectorClient,
    credentials: ICredentialProvider,
    settings: HookSettings,
) -> HookPipelineComponents:
    """Assemble shared hook execution pipeline components."""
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
    return HookPipelineComponents(
        redis_client=redis_client,
        deduplicator=deduplicator,
        dispatcher=dispatcher,
        cipher=cipher,
    )
