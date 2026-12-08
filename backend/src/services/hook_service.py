from datetime import UTC, datetime
from uuid import UUID

from src.engine.catalog import get_service_definition
from src.hooks.crypto import WebhookSecretCipher
from src.hooks.poller import HookPoller
from src.repositories.hook_repository import HookContext, IHookRepository
from src.schemas.hooks import (
    HookPollNowResponse,
    HookResponse,
    HookTriggerType,
    HookUpdateRequest,
    WebhookSecretRotateResponse,
)


class HookNotFoundError(Exception):
    """Raised when no hook exists for the given workflow owned by the requesting user."""

    def __init__(self, workflow_id: UUID) -> None:
        self.workflow_id = workflow_id
        super().__init__(f"Hook for workflow '{workflow_id}' not found.")


class HookConfigurationError(Exception):
    """Raised when a requested hook configuration is incompatible with the trigger catalog."""


def _supported_trigger_types(ctx: HookContext) -> list[HookTriggerType]:
    svc_def = get_service_definition(ctx.service_name)
    action_def = svc_def.actions.get(ctx.workflow.trigger.action) if svc_def is not None else None
    if action_def is None or not action_def.trigger_types:
        return ["poll"]
    return list(action_def.trigger_types)


def _build_webhook_url(ctx: HookContext, *, public_base_url: str = "") -> str | None:
    supported = _supported_trigger_types(ctx)
    if "webhook" not in supported:
        return None
    path = f"/api/v1/webhooks/{ctx.service_name}/{ctx.hook_id}"
    base = public_base_url.strip().rstrip("/")
    return f"{base}{path}" if base else path


def _context_to_response(ctx: HookContext, *, public_base_url: str = "") -> HookResponse:
    return HookResponse(
        id=ctx.hook_id,
        area_id=ctx.area_id,
        service=ctx.service_name,
        action=ctx.workflow.trigger.action,
        trigger_type=ctx.trigger_type,
        supported_trigger_types=_supported_trigger_types(ctx),
        poll_interval_sec=ctx.poll_interval_sec,
        enabled=ctx.enabled,
        last_cursor=ctx.last_cursor,
        last_polled_at=ctx.last_polled_at,
        next_poll_at=ctx.next_poll_at,
        consecutive_errors=ctx.consecutive_errors,
        last_error_code=ctx.last_error_code,
        has_webhook_secret=ctx.has_webhook_secret,
        webhook_url=_build_webhook_url(ctx, public_base_url=public_base_url),
        created_at=ctx.created_at,
    )


class HookService:
    """Application service orchestrating hook inspection, configuration, secret rotation, and manual polling."""

    def __init__(
        self,
        repository: IHookRepository,
        poller: HookPoller,
        cipher: WebhookSecretCipher,
        *,
        public_base_url: str = "",
    ) -> None:
        self._repository = repository
        self._poller = poller
        self._cipher = cipher
        self._public_base_url = public_base_url

    async def get_hook(self, user_id: UUID, workflow_id: UUID) -> HookResponse:
        """Return hook details for an owned workflow."""
        ctx = await self._repository.get_by_area(user_id, workflow_id)
        if ctx is None:
            raise HookNotFoundError(workflow_id)
        return _context_to_response(ctx, public_base_url=self._public_base_url)

    async def update_hook(
        self,
        user_id: UUID,
        workflow_id: UUID,
        payload: HookUpdateRequest,
    ) -> HookResponse:
        """Validate and update hook trigger_type, poll_interval_sec, or enabled state."""
        existing = await self._repository.get_by_area(user_id, workflow_id)
        if existing is None:
            raise HookNotFoundError(workflow_id)

        if payload.trigger_type is not None:
            supported = _supported_trigger_types(existing)
            if payload.trigger_type not in supported:
                raise HookConfigurationError(
                    f"Trigger '{existing.service_name}.{existing.workflow.trigger.action}' "
                    f"does not support trigger_type='{payload.trigger_type}' "
                    f"(supported: {', '.join(supported)})."
                )

        updated = await self._repository.configure_hook(
            user_id,
            workflow_id,
            trigger_type=payload.trigger_type,
            poll_interval_sec=payload.poll_interval_sec,
            enabled=payload.enabled,
        )
        if updated is None:
            raise HookNotFoundError(workflow_id)
        return _context_to_response(updated, public_base_url=self._public_base_url)

    async def rotate_webhook_secret(
        self,
        user_id: UUID,
        workflow_id: UUID,
    ) -> WebhookSecretRotateResponse:
        """Generate, encrypt (AES-256-GCM), store, and return a new webhook secret once."""
        existing = await self._repository.get_by_area(user_id, workflow_id)
        if existing is None:
            raise HookNotFoundError(workflow_id)

        webhook_url = _build_webhook_url(existing, public_base_url=self._public_base_url)
        if webhook_url is None:
            raise HookConfigurationError(
                f"Trigger '{existing.service_name}.{existing.workflow.trigger.action}' "
                "does not support incoming webhooks."
            )

        plaintext_secret = self._cipher.generate_secret()
        bundle = self._cipher.encrypt(existing.hook_id, plaintext_secret)
        updated = await self._repository.rotate_webhook_secret(
            user_id,
            workflow_id,
            encrypted_secret=bundle.ciphertext_b64,
            nonce=bundle.nonce_b64,
            secret_hash=bundle.secret_hash,
        )
        if updated is None:
            raise HookNotFoundError(workflow_id)

        return WebhookSecretRotateResponse(
            hook_id=updated.hook_id,
            area_id=updated.area_id,
            webhook_url=webhook_url,
            webhook_secret=plaintext_secret,
            rotated_at=datetime.now(UTC),
        )

    async def poll_now(self, user_id: UUID, workflow_id: UUID) -> HookPollNowResponse:
        """Run one immediate polling cycle for an owned workflow hook."""
        ctx = await self._repository.get_by_area(user_id, workflow_id)
        if ctx is None:
            raise HookNotFoundError(workflow_id)

        supported = _supported_trigger_types(ctx)
        if "poll" not in supported:
            raise HookConfigurationError(
                f"Trigger '{ctx.service_name}.{ctx.workflow.trigger.action}' does not support polling."
            )

        outcome = await self._poller.poll_hook(ctx, force=True)
        return HookPollNowResponse(
            hook_id=outcome.hook_id,
            status=outcome.status,
            events_fetched=outcome.events_fetched,
            events_dispatched=outcome.events_dispatched,
            events_deduplicated=outcome.events_deduplicated,
            next_cursor=outcome.next_cursor,
            execution_log_ids=outcome.execution_log_ids,
            error_code=outcome.error_code,
            next_poll_at=outcome.next_poll_at,
        )
