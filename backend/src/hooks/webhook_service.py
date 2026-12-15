import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from uuid import UUID, uuid4

import httpx

from src.clients.connectors import ConnectorClientError
from src.hooks.crypto import WebhookSecretCipher, WebhookSecretCipherError
from src.hooks.deduplicator import IEventDeduplicator
from src.hooks.dispatcher import IWorkflowTriggerDispatcher
from src.hooks.schedule_poller import NormalizedTriggerEvent
from src.logger.logger import logger as AppLogger
from src.repositories.hook_repository import HookContext, IHookRepository

log = AppLogger("hooks.webhooks")

WebhookResultStatus = Literal["dispatched", "duplicate", "ignored", "pong"]


class WebhookError(Exception):
    """Typed HTTP-level error raised during incoming webhook ingestion."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class IConnectorWebhookGateway(Protocol):
    """Minimal connector gateway interface required by WebhookIngestionService."""

    async def parse_github_webhook(
        self,
        raw_body: str,
        signature_256: str | None,
        event_type: str,
        webhook_secret: str,
        delivery_id: str | None = None,
    ) -> dict[str, Any]:
        """Verify HMAC-SHA256 signature and normalize a raw GitHub webhook payload."""
        ...


@dataclass(frozen=True)
class WebhookIngestionResult:
    """Structured result of ingesting one external webhook delivery."""

    status: WebhookResultStatus
    hook_id: UUID
    event_id: str | None = None
    execution_log_id: int | None = None
    detail: str | None = None


def _matches_github_trigger_filters(
    *,
    ctx: HookContext,
    parsed_action: str | None,
    event_payload: dict[str, Any],
    raw_body_json: dict[str, Any],
) -> bool:
    trigger = ctx.workflow.trigger
    if parsed_action != trigger.action:
        return False

    cfg = trigger.config
    expected_owner = str(cfg.get("owner") or "").strip().lower()
    expected_repo = str(cfg.get("repo") or "").strip().lower()
    if expected_owner and expected_repo:
        actual_repo = str(event_payload.get("repo") or "").strip().lower()
        if actual_repo != f"{expected_owner}/{expected_repo}":
            return False

    if trigger.action == "pull_request_opened":
        expected_base = str(cfg.get("base_branch") or "").strip()
        if expected_base:
            pr_obj = raw_body_json.get("pull_request") or {}
            actual_base = str((pr_obj.get("base") or {}).get("ref") or "").strip()
            if actual_base != expected_base:
                return False

    if trigger.action == "issue_created":
        expected_label = str(cfg.get("label") or "").strip().lower()
        if expected_label:
            issue_obj = raw_body_json.get("issue") or {}
            labels = [
                str(lbl.get("name") or "").strip().lower()
                for lbl in (issue_obj.get("labels") or [])
                if isinstance(lbl, dict)
            ]
            single_label = str((raw_body_json.get("label") or {}).get("name") or "").strip().lower()
            if expected_label not in labels and expected_label != single_label:
                return False

    return True


class WebhookIngestionService:
    """Ingests external webhooks with HMAC verification, trigger filtering, deduplication, and dispatch."""

    def __init__(
        self,
        hook_repository: IHookRepository,
        connector_gateway: IConnectorWebhookGateway,
        deduplicator: IEventDeduplicator,
        dispatcher: IWorkflowTriggerDispatcher,
        cipher: WebhookSecretCipher,
        *,
        max_body_bytes: int = 1_048_576,
    ) -> None:
        self._hooks = hook_repository
        self._connectors = connector_gateway
        self._deduplicator = deduplicator
        self._dispatcher = dispatcher
        self._cipher = cipher
        self._max_body_bytes = max_body_bytes

    async def ingest_github_webhook(
        self,
        *,
        hook_id: UUID,
        raw_body: bytes,
        signature_256: str | None,
        event_type: str | None,
        delivery_id: str | None = None,
    ) -> WebhookIngestionResult:
        """Verify, filter, deduplicate, and dispatch an incoming GitHub webhook delivery."""
        if len(raw_body) > self._max_body_bytes:
            raise WebhookError(413, "Webhook payload exceeds maximum allowed size.")

        if not event_type:
            raise WebhookError(400, "Missing X-GitHub-Event header.")

        ctx = await self._hooks.get_by_id(hook_id)
        if ctx is None or ctx.service_name != "github":
            raise WebhookError(404, f"GitHub webhook hook '{hook_id}' not found.")

        if not ctx.is_active:
            return WebhookIngestionResult(
                status="ignored",
                hook_id=hook_id,
                detail="Hook or workflow is currently disabled.",
            )

        if not ctx.has_webhook_secret:
            raise WebhookError(401, "Webhook secret is not configured for this hook.")

        try:
            webhook_secret = self._cipher.decrypt(
                hook_id,
                ctx.webhook_secret_encrypted or "",
                ctx.webhook_secret_nonce or "",
            )
        except WebhookSecretCipherError as exc:
            log.log(f"Webhook secret decryption failed for hook={hook_id}", "ERROR")
            raise WebhookError(500, "Unable to authenticate webhook secret configuration.") from exc

        try:
            raw_text = raw_body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WebhookError(400, "Webhook body must be valid UTF-8.") from exc

        try:
            parsed = await self._connectors.parse_github_webhook(
                raw_body=raw_text,
                signature_256=signature_256,
                event_type=event_type,
                webhook_secret=webhook_secret,
                delivery_id=delivery_id,
            )
        except ConnectorClientError as exc:
            raise WebhookError(exc.status_code, exc.detail) from exc
        except httpx.TimeoutException as exc:
            raise WebhookError(504, "GitHub connector timed out while verifying webhook.") from exc
        except httpx.HTTPError as exc:
            raise WebhookError(503, "GitHub connector is temporarily unavailable.") from exc

        if event_type == "ping":
            return WebhookIngestionResult(
                status="pong",
                hook_id=hook_id,
                event_id=delivery_id,
                detail="GitHub webhook ping acknowledged.",
            )

        if not parsed.get("handled") or not isinstance(parsed.get("event"), dict):
            return WebhookIngestionResult(
                status="ignored",
                hook_id=hook_id,
                event_id=delivery_id,
                detail=str(parsed.get("message") or "Event type ignored."),
            )

        raw_event = parsed["event"]
        event = NormalizedTriggerEvent(
            event_id=str(raw_event["event_id"]),
            event_hash=str(raw_event["event_hash"]),
            payload=dict(raw_event["payload"]),
        )

        try:
            raw_json = json.loads(raw_text)
        except json.JSONDecodeError:
            raw_json = {}

        if not _matches_github_trigger_filters(
            ctx=ctx,
            parsed_action=parsed.get("action"),
            event_payload=event.payload,
            raw_body_json=raw_json if isinstance(raw_json, dict) else {},
        ):
            return WebhookIngestionResult(
                status="ignored",
                hook_id=hook_id,
                event_id=event.event_id,
                detail="Event did not match workflow trigger filters.",
            )

        claim = await self._deduplicator.try_claim(
            hook_id=hook_id,
            event_hash=event.event_hash,
            event_id=event.event_id,
            source="webhook",
        )
        if not claim.claimed:
            return WebhookIngestionResult(
                status="duplicate",
                hook_id=hook_id,
                event_id=event.event_id,
                detail=f"Event already processed ({claim.layer}).",
            )

        await self._hooks.update_last_event_hash(hook_id, last_event_hash=event.event_hash)
        dispatch_result = await self._dispatcher.dispatch(
            area_id=ctx.area_id,
            user_id=ctx.user_id,
            hook_id=hook_id,
            workflow=ctx.workflow,
            event=event,
        )
        if dispatch_result.execution_log_id is not None:
            await self._deduplicator.attach_execution_log(
                claim.hook_event_id,
                dispatch_result.execution_log_id,
            )

        log.log(
            f"Dispatched GitHub webhook hook={hook_id} event_id={event.event_id} "
            f"log_id={dispatch_result.execution_log_id}",
            "INFO",
        )
        return WebhookIngestionResult(
            status="dispatched",
            hook_id=hook_id,
            event_id=event.event_id,
            execution_log_id=dispatch_result.execution_log_id,
            detail="Webhook verified and workflow dispatched.",
        )

    async def ingest_custom_webhook(
        self,
        *,
        hook_id: UUID,
        raw_body: bytes,
        headers: dict[str, str],
        method: str = "POST",
        request_id: str | None = None,
        signature_256: str | None = None,
        webhook_token: str | None = None,
    ) -> WebhookIngestionResult:
        """Ingest a generic incoming HTTP webhook call for a `webhook.incoming_http` workflow."""
        if len(raw_body) > self._max_body_bytes:
            raise WebhookError(413, f"Webhook payload exceeds {self._max_body_bytes} bytes limit.")

        ctx = await self._hooks.get_by_id(hook_id)
        if ctx is None or ctx.service_name != "webhook":
            raise WebhookError(404, f"Custom webhook hook '{hook_id}' not found.")

        if not ctx.is_active:
            return WebhookIngestionResult(
                status="ignored",
                hook_id=hook_id,
                detail="Workflow or hook is disabled.",
            )

        # Optional secret validation: enforced whenever a webhook secret is configured on the hook.
        if ctx.webhook_secret_encrypted and ctx.webhook_secret_nonce:
            try:
                expected_secret = self._cipher.decrypt(
                    ctx.webhook_secret_encrypted,
                    ctx.webhook_secret_nonce,
                )
            except WebhookSecretCipherError as exc:
                raise WebhookError(500, "Failed to decrypt webhook secret.") from exc

            valid_token = bool(webhook_token) and hmac.compare_digest(webhook_token, expected_secret)
            expected_sig = "sha256=" + hmac.new(expected_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
            valid_sig = bool(signature_256) and hmac.compare_digest(signature_256, expected_sig)
            if not (valid_token or valid_sig):
                raise WebhookError(401, "Invalid webhook secret or HMAC signature.")

        raw_text = raw_body.decode("utf-8", errors="replace")
        try:
            parsed_body: Any = json.loads(raw_text) if raw_text.strip() else {}
        except json.JSONDecodeError:
            parsed_body = {"raw": raw_text}

        safe_headers = {
            k.lower(): v
            for k, v in headers.items()
            if k.lower() not in {"authorization", "cookie", "x-webhook-secret", "x-hub-signature-256"}
        }
        now_iso = datetime.now(UTC).isoformat()
        event_id = (request_id or "").strip() or f"wh-{uuid4().hex}"
        event_hash = hashlib.sha256(f"webhook:{hook_id}:{event_id}".encode()).hexdigest()

        event = NormalizedTriggerEvent(
            event_id=event_id,
            event_hash=event_hash,
            payload={
                "method": method.upper(),
                "body": parsed_body,
                "headers": safe_headers,
                "received_at": now_iso,
            },
        )

        claim = await self._deduplicator.try_claim(
            hook_id=hook_id,
            event_hash=event.event_hash,
            event_id=event.event_id,
            source="webhook",
        )
        if not claim.claimed:
            return WebhookIngestionResult(
                status="duplicate",
                hook_id=hook_id,
                event_id=event.event_id,
                detail=f"Event already processed ({claim.layer}).",
            )

        await self._hooks.update_last_event_hash(hook_id, last_event_hash=event.event_hash)
        dispatch_result = await self._dispatcher.dispatch(
            area_id=ctx.area_id,
            user_id=ctx.user_id,
            hook_id=hook_id,
            workflow=ctx.workflow,
            event=event,
        )
        if dispatch_result.execution_log_id is not None:
            await self._deduplicator.attach_execution_log(
                claim.hook_event_id,
                dispatch_result.execution_log_id,
            )

        log.log(
            f"Dispatched custom webhook hook={hook_id} event_id={event.event_id} "
            f"log_id={dispatch_result.execution_log_id}",
            "INFO",
        )
        return WebhookIngestionResult(
            status="dispatched",
            hook_id=hook_id,
            event_id=event.event_id,
            execution_log_id=dispatch_result.execution_log_id,
            detail="Custom webhook accepted and workflow dispatched.",
        )
