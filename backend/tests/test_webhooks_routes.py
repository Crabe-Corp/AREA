import hashlib
import hmac
import json
from dataclasses import replace
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr

from src.clients.connectors import ConnectorClientError
from src.dependencies.auth import InMemoryCredentialProvider
from src.engine.policies import UserCredentialRecord
from src.engine.runner import WorkflowRunner
from src.hooks.crypto import WebhookSecretCipher
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.webhook_service import WebhookIngestionService
from src.main import create_app
from src.repositories.hook_repository import HookContext, InMemoryHookRepository
from src.repositories.workflow_repository import InMemoryWorkflowRepository
from src.routes.webhooks import get_webhook_ingestion_service
from src.schemas.workflows import ReactionSpec, TriggerSpec, WorkflowCreateRequest


def _sign_github(raw_body: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"sha256={digest}"


class FakeGitHubWebhookGateway:
    """Faithful in-process mirror of svc_github /webhooks/parse + reaction execution."""

    def __init__(self) -> None:
        self.reaction_calls: list[dict[str, Any]] = []

    async def check_health(self, _service_name: str) -> bool:
        return True

    async def fetch_manifest(self, _service_name: str) -> dict[str, Any] | None:
        return None

    async def verify_credentials(self, _service_name: str, _credentials: dict[str, Any]) -> dict[str, Any]:
        return {"valid": True}

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        self.reaction_calls.append(
            {"service": service_name, "reaction": reaction_name, "config": config}
        )
        return {"status": "success", "external_id": "msg-1", "output": {"message_id": "msg-1"}}

    async def parse_github_webhook(
        self,
        raw_body: str,
        signature_256: str | None,
        event_type: str,
        webhook_secret: str,
        delivery_id: str | None = None,
    ) -> dict[str, Any]:
        expected = _sign_github(raw_body, webhook_secret)
        if not signature_256 or not hmac.compare_digest(expected, signature_256):
            raise ConnectorClientError(401, "Invalid or missing GitHub X-Hub-Signature-256 signature.")

        try:
            body = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise ConnectorClientError(400, "Webhook payload is not valid JSON.") from exc

        if event_type == "ping":
            return {"handled": True, "action": None, "event": None, "message": "Webhook ping acknowledged."}

        repo_full = str((body.get("repository") or {}).get("full_name") or "")
        gh_action = str(body.get("action") or "")

        if event_type == "pull_request" and gh_action in ("opened", "reopened", "synchronize"):
            pr = body.get("pull_request") or {}
            event_id = delivery_id or f"{pr.get('id', '')}:{(pr.get('head') or {}).get('sha', '')}"
            event_hash = hashlib.sha256(f"github:pull_request_opened:{repo_full}:{event_id}".encode()).hexdigest()
            return {
                "handled": True,
                "action": "pull_request_opened",
                "event": {
                    "event_id": event_id,
                    "event_hash": event_hash,
                    "payload": {
                        "repo": repo_full,
                        "number": int(pr.get("number", 0)),
                        "title": str(pr.get("title") or ""),
                        "author": str((pr.get("user") or {}).get("login") or "unknown"),
                        "branch": str((pr.get("head") or {}).get("ref") or ""),
                        "url": str(pr.get("html_url") or ""),
                    },
                },
            }

        if event_type == "issues" and gh_action in ("opened", "labeled"):
            issue = body.get("issue") or {}
            event_id = delivery_id or f"{issue.get('id', '')}:{gh_action}"
            event_hash = hashlib.sha256(f"github:issue_created:{repo_full}:{event_id}".encode()).hexdigest()
            return {
                "handled": True,
                "action": "issue_created",
                "event": {
                    "event_id": event_id,
                    "event_hash": event_hash,
                    "payload": {
                        "repo": repo_full,
                        "number": int(issue.get("number", 0)),
                        "title": str(issue.get("title") or ""),
                        "author": str((issue.get("user") or {}).get("login") or "unknown"),
                        "branch": "",
                        "url": str(issue.get("html_url") or ""),
                    },
                },
            }

        return {"handled": False, "action": None, "event": None, "message": "Ignored"}


def _setup_webhook_app(
    *,
    action: str = "pull_request_opened",
    trigger_config: dict[str, Any] | None = None,
    enabled: bool = True,
    with_secret: bool = True,
    max_body_bytes: int = 1_048_576,
) -> tuple[TestClient, HookContext, str, FakeGitHubWebhookGateway, InMemoryWorkflowRepository]:
    user_id = uuid4()
    wf_repo = InMemoryWorkflowRepository()
    hook_repo = InMemoryHookRepository()
    gateway = FakeGitHubWebhookGateway()
    creds = InMemoryCredentialProvider()
    creds.set_credentials(
        user_id,
        UserCredentialRecord(service="discord", credentials={"bot_token": SecretStr("discord-tok")}),
    )
    cipher = WebhookSecretCipher("unit-test-webhook-encryption-key")

    spec = WorkflowCreateRequest(
        name="GitHub PR -> Discord",
        enabled=enabled,
        trigger=TriggerSpec(
            service="github",
            action=action,
            config=trigger_config or {"owner": "Crabe-Corp", "repo": "AREA"},
            trigger_type="webhook",
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "PR #{{ trigger.number }}: {{ trigger.title }}",
                },
            )
        ],
    )
    area_id = uuid4()
    ctx = hook_repo.register_for_workflow(
        area_id=area_id,
        user_id=user_id,
        workflow=spec,
        trigger_type="webhook",
    )
    secret = "whsec_super_secret_123456"
    if with_secret:
        bundle = cipher.encrypt(ctx.hook_id, secret)
        ctx = hook_repo.add_hook(
            replace(
                ctx,
                webhook_secret_encrypted=bundle.ciphertext_b64,
                webhook_secret_nonce=bundle.nonce_b64,
                webhook_secret_hash=bundle.secret_hash,
            )
        )

    dedup = HybridEventDeduplicator(event_store=hook_repo, redis_client=None)
    runner = WorkflowRunner(connector_gateway=gateway, credential_provider=creds)
    dispatcher = InlineWorkflowDispatcher(runner=runner, log_sink=wf_repo)
    service = WebhookIngestionService(
        hook_repository=hook_repo,
        connector_gateway=gateway,
        deduplicator=dedup,
        dispatcher=dispatcher,
        cipher=cipher,
        max_body_bytes=max_body_bytes,
    )

    app = create_app(enable_scheduler=False)
    app.dependency_overrides[get_webhook_ingestion_service] = lambda: service
    return TestClient(app), ctx, secret, gateway, wf_repo


def _pr_payload(
    *,
    repo: str = "Crabe-Corp/AREA",
    base_branch: str = "dev",
    action: str = "opened",
) -> str:
    return json.dumps(
        {
            "action": action,
            "repository": {"full_name": repo},
            "pull_request": {
                "id": 4200,
                "number": 42,
                "title": "feat(hooks): MVP-11",
                "html_url": "https://github.com/Crabe-Corp/AREA/pull/42",
                "user": {"login": "lucas"},
                "head": {"ref": "feature/backend/MVP-11", "sha": "deadbeef"},
                "base": {"ref": base_branch},
            },
        }
    )


def test_github_webhook_valid_pr_dispatches_and_deduplicates_replay() -> None:
    client, ctx, secret, gateway, wf_repo = _setup_webhook_app()
    body = _pr_payload()
    headers = {
        "X-Hub-Signature-256": _sign_github(body, secret),
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": "delivery-001",
        "Content-Type": "application/json",
    }

    first = client.post(f"/api/v1/webhooks/github/{ctx.hook_id}", content=body, headers=headers)
    assert first.status_code == 200
    data = first.json()
    assert data["status"] == "dispatched"
    assert data["event_id"] == "delivery-001"
    assert data["execution_log_id"] == 1
    assert len(gateway.reaction_calls) == 1
    assert gateway.reaction_calls[0]["config"]["content"] == "PR #42: feat(hooks): MVP-11"
    assert len(wf_repo._logs) == 1

    # Replay exact same webhook delivery -> deduplicated, zero double execution
    replay = client.post(f"/api/v1/webhooks/github/{ctx.hook_id}", content=body, headers=headers)
    assert replay.status_code == 200
    assert replay.json()["status"] == "duplicate"
    assert len(gateway.reaction_calls) == 1


def test_github_webhook_ping_and_invalid_signature() -> None:
    client, ctx, secret, _gateway, _wf_repo = _setup_webhook_app()
    ping_body = json.dumps({"zen": "Keep it logically awesome."})

    # Invalid signature -> 401
    bad = client.post(
        f"/api/v1/webhooks/github/{ctx.hook_id}",
        content=ping_body,
        headers={
            "X-Hub-Signature-256": "sha256=0000000000000000",
            "X-GitHub-Event": "ping",
            "X-GitHub-Delivery": "ping-bad",
        },
    )
    assert bad.status_code == 401

    # Valid signature ping -> 200 pong
    ok = client.post(
        f"/api/v1/webhooks/github/{ctx.hook_id}",
        content=ping_body,
        headers={
            "X-Hub-Signature-256": _sign_github(ping_body, secret),
            "X-GitHub-Event": "ping",
            "X-GitHub-Delivery": "ping-ok",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "pong"


def test_github_webhook_filters_repo_base_branch_and_disabled_hook() -> None:
    client, ctx, secret, gateway, _wf_repo = _setup_webhook_app(
        trigger_config={"owner": "Crabe-Corp", "repo": "AREA", "base_branch": "main"}
    )

    # Wrong repository -> ignored
    wrong_repo = _pr_payload(repo="Other-Org/Other-Repo", base_branch="main")
    resp_repo = client.post(
        f"/api/v1/webhooks/github/{ctx.hook_id}",
        content=wrong_repo,
        headers={
            "X-Hub-Signature-256": _sign_github(wrong_repo, secret),
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "del-wrong-repo",
        },
    )
    assert resp_repo.status_code == 200
    assert resp_repo.json()["status"] == "ignored"

    # Wrong base_branch -> ignored
    wrong_branch = _pr_payload(repo="Crabe-Corp/AREA", base_branch="dev")
    resp_branch = client.post(
        f"/api/v1/webhooks/github/{ctx.hook_id}",
        content=wrong_branch,
        headers={
            "X-Hub-Signature-256": _sign_github(wrong_branch, secret),
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "del-wrong-branch",
        },
    )
    assert resp_branch.status_code == 200
    assert resp_branch.json()["status"] == "ignored"
    assert len(gateway.reaction_calls) == 0

    # Disabled workflow -> ignored without verifying or dispatching
    client_disabled, ctx_disabled, secret_disabled, gateway_disabled, _ = _setup_webhook_app(enabled=False)
    body = _pr_payload()
    resp_disabled = client_disabled.post(
        f"/api/v1/webhooks/github/{ctx_disabled.hook_id}",
        content=body,
        headers={
            "X-Hub-Signature-256": _sign_github(body, secret_disabled),
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "del-disabled",
        },
    )
    assert resp_disabled.status_code == 200
    assert resp_disabled.json()["status"] == "ignored"
    assert len(gateway_disabled.reaction_calls) == 0


def test_github_webhook_error_cases() -> None:
    client, ctx, secret, _gateway, _wf_repo = _setup_webhook_app(max_body_bytes=64)

    # Unknown hook ID -> 404
    resp_404 = client.post(
        f"/api/v1/webhooks/github/{UUID('00000000-0000-0000-0000-000000009999')}",
        content="{}",
        headers={"X-GitHub-Event": "ping"},
    )
    assert resp_404.status_code == 404

    # Missing X-GitHub-Event -> 400
    resp_400 = client.post(f"/api/v1/webhooks/github/{ctx.hook_id}", content="{}")
    assert resp_400.status_code == 400

    # Payload exceeding max_body_bytes -> 413
    oversized = "{" + ("a" * 100) + "}"
    resp_413 = client.post(
        f"/api/v1/webhooks/github/{ctx.hook_id}",
        content=oversized,
        headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": _sign_github(oversized, secret)},
    )
    assert resp_413.status_code == 413

    # Missing webhook secret configured -> 401
    client_nosec, ctx_nosec, _, _, _ = _setup_webhook_app(with_secret=False)
    resp_nosec = client_nosec.post(
        f"/api/v1/webhooks/github/{ctx_nosec.hook_id}",
        content="{}",
        headers={"X-GitHub-Event": "ping"},
    )
    assert resp_nosec.status_code == 401
