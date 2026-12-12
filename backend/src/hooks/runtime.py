from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.connectors import ConnectorClient
from src.db.session import get_db
from src.engine.broker import RedisWorkflowBroker
from src.engine.policies import ICredentialProvider, IExecutionLogSink
from src.engine.runner import WorkflowRunner
from src.hooks.config import HookSettings
from src.hooks.crypto import WebhookSecretCipher
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.dispatcher import (
    InlineWorkflowDispatcher,
    IWorkflowTriggerDispatcher,
    RedisQueueWorkflowDispatcher,
)
from src.hooks.redis_client import get_redis_client
from src.repositories.hook_repository import IHookRepository, PostgresHookRepository
from src.repositories.workflow_repository import PostgresWorkflowRepository
from src.worker_config import get_worker_settings


@dataclass(frozen=True)
class HookPipelineComponents:
    """Shared deduplicator, dispatcher, cipher, and Redis handle for hooks and webhooks."""

    redis_client: Any | None
    deduplicator: HybridEventDeduplicator
    dispatcher: IWorkflowTriggerDispatcher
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
    worker_settings = get_worker_settings()
    dispatcher: IWorkflowTriggerDispatcher
    if redis_client is not None and worker_settings.worker_async_execution_enabled:
        dispatcher = RedisQueueWorkflowDispatcher(
            broker=RedisWorkflowBroker(redis_client, worker_settings),
            log_sink=log_sink,
        )
    else:
        runner = WorkflowRunner(
            connector_gateway=connectors,
            credential_provider=credentials,
            timeout_policy=worker_settings.to_timeout_policy(),
            retry_policy=worker_settings.to_retry_policy(),
        )
        dispatcher = InlineWorkflowDispatcher(runner=runner, log_sink=log_sink)
    cipher = WebhookSecretCipher(settings.effective_encryption_key_material)
    return HookPipelineComponents(
        redis_client=redis_client,
        deduplicator=deduplicator,
        dispatcher=dispatcher,
        cipher=cipher,
    )
