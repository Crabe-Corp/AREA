from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr

from src.dependencies.auth import DEFAULT_DEV_USER_ID, InMemoryCredentialProvider
from src.engine.policies import UserCredentialRecord
from src.engine.runner import WorkflowRunner
from src.hooks.crypto import WebhookSecretCipher
from src.hooks.deduplicator import InMemoryEventDeduplicator
from src.hooks.dispatcher import InlineWorkflowDispatcher
from src.hooks.lock import NoOpHookLock
from src.hooks.poller import HookPoller
from src.main import create_app
from src.repositories.hook_repository import HookContext, InMemoryHookRepository
from src.repositories.workflow_repository import (
    InMemoryWorkflowRepository,
    _resolve_hook_params,
)
from src.routes.hooks import get_hook_service
from src.schemas.workflows import ReactionSpec, TriggerSpec, WorkflowCreateRequest
from src.services.hook_service import HookService


class StubGateway:
    def __init__(self) -> None:
        self.events_to_return: list[dict[str, Any]] = []
        self.reaction_calls: list[dict[str, Any]] = []

    async def check_health(self, _service_name: str) -> bool:
        return True

    async def fetch_manifest(self, _service_name: str) -> dict[str, Any] | None:
        return None

    async def verify_credentials(self, _service_name: str, _credentials: dict[str, Any]) -> dict[str, Any]:
        return {"valid": True}

    async def poll_action(self, **_kwargs: Any) -> dict[str, Any]:
        return {
            "events": list(self.events_to_return),
            "next_cursor": "cursor-42",
            "last_event_hash": "hash-42",
        }

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        self.reaction_calls.append(
            {
                "service": service_name,
                "reaction": reaction_name,
                "credentials": credentials,
                "config": config,
                "timeout_sec": timeout_sec,
            }
        )
        return {"status": "success", "external_id": "id-1", "output": {"message_id": "id-1"}}


def _build_hooks_test_client(
    *,
    service_name: str = "github",
    action_name: str = "pull_request_opened",
    trigger_config: dict[str, Any] | None = None,
    encryption_key: str = "test-hook-cipher-key",
) -> tuple[TestClient, HookContext, InMemoryHookRepository, StubGateway]:
    wf_repo = InMemoryWorkflowRepository()
    hook_repo = InMemoryHookRepository()
    gateway = StubGateway()
    creds = InMemoryCredentialProvider()
    creds.set_credentials(
        DEFAULT_DEV_USER_ID,
        UserCredentialRecord(service="github", credentials={"access_token": SecretStr("ghp_tok")}),
    )
    creds.set_credentials(
        DEFAULT_DEV_USER_ID,
        UserCredentialRecord(service="discord", credentials={"bot_token": SecretStr("bot_tok")}),
    )

    spec = WorkflowCreateRequest(
        name="Hook Route Test",
        enabled=True,
        trigger=TriggerSpec(
            service=service_name,
            action=action_name,
            config=trigger_config
            or (
                {"owner": "Crabe-Corp", "repo": "AREA"}
                if service_name == "github"
                else {"channel_id": "123456789012345678"}
            ),
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "Triggered"},
            )
        ],
    )
    area_id = uuid4()
    ctx = hook_repo.register_for_workflow(
        area_id=area_id,
        user_id=DEFAULT_DEV_USER_ID,
        workflow=spec,
        trigger_type="poll",
        poll_interval_sec=60,
    )

    poller = HookPoller(
        hook_repository=hook_repo,
        connector_gateway=gateway,
        credential_provider=creds,
        deduplicator=InMemoryEventDeduplicator(),
        dispatcher=InlineWorkflowDispatcher(WorkflowRunner(gateway, creds), wf_repo),
        hook_lock=NoOpHookLock(),
    )
    cipher = WebhookSecretCipher(encryption_key)
    service = HookService(
        repository=hook_repo,
        poller=poller,
        cipher=cipher,
        public_base_url="https://area.example.com",
    )

    app = create_app(enable_scheduler=False)
    app.dependency_overrides[get_hook_service] = lambda: service
    return TestClient(app), ctx, hook_repo, gateway


def test_get_and_patch_hook_lifecycle() -> None:
    client, ctx, _repo, _gateway = _build_hooks_test_client(service_name="github")

    # GET initial hook
    res = client.get(f"/api/v1/workflows/{ctx.area_id}/hook")
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == str(ctx.hook_id)
    assert body["service"] == "github"
    assert body["trigger_type"] == "poll"
    assert set(body["supported_trigger_types"]) == {"webhook", "poll"}
    assert body["has_webhook_secret"] is False
    assert body["webhook_url"] == f"https://area.example.com/api/v1/webhooks/github/{ctx.hook_id}"

    # PATCH to webhook mode + custom interval
    patched = client.patch(
        f"/api/v1/workflows/{ctx.area_id}/hook",
        json={"trigger_type": "webhook", "poll_interval_sec": 120, "enabled": False},
    )
    assert patched.status_code == 200
    p_body = patched.json()
    assert p_body["trigger_type"] == "webhook"
    assert p_body["poll_interval_sec"] == 120
    assert p_body["enabled"] is False

    # Other user cannot access hook (multi-tenant isolation)
    other_user = str(UUID("00000000-0000-0000-0000-000000000002"))
    forbidden = client.get(
        f"/api/v1/workflows/{ctx.area_id}/hook",
        headers={"X-User-Id": other_user},
    )
    assert forbidden.status_code == 404


def test_patch_rejects_unsupported_trigger_type_on_discord() -> None:
    client, ctx, _repo, _gateway = _build_hooks_test_client(
        service_name="discord",
        action_name="new_message",
    )

    res = client.patch(
        f"/api/v1/workflows/{ctx.area_id}/hook",
        json={"trigger_type": "webhook"},
    )
    assert res.status_code == 422

    # Rotating webhook secret on poll-only Discord trigger also returns 422
    rot = client.post(f"/api/v1/workflows/{ctx.area_id}/hook/rotate-secret")
    assert rot.status_code == 422


def test_rotate_webhook_secret_encrypts_at_rest_and_never_exposes_in_get() -> None:
    client, ctx, repo, _gateway = _build_hooks_test_client(service_name="github")

    rot = client.post(f"/api/v1/workflows/{ctx.area_id}/hook/rotate-secret")
    assert rot.status_code == 200
    rot_body = rot.json()
    plaintext = rot_body["webhook_secret"]
    assert len(plaintext) >= 32
    assert rot_body["webhook_url"] == f"https://area.example.com/api/v1/webhooks/github/{ctx.hook_id}"

    # Verify stored value is encrypted (never plaintext)
    stored = repo._hooks[ctx.hook_id]
    assert stored.webhook_secret_encrypted is not None
    assert stored.webhook_secret_nonce is not None
    assert plaintext not in stored.webhook_secret_encrypted

    # GET /hook indicates has_webhook_secret=True and does NOT contain plaintext secret
    inspect = client.get(f"/api/v1/workflows/{ctx.area_id}/hook")
    assert inspect.status_code == 200
    assert inspect.json()["has_webhook_secret"] is True
    assert plaintext not in inspect.text

    # Unconfigured cipher returns 503
    client_nokey, ctx_nokey, _, _ = _build_hooks_test_client(encryption_key="")
    res_503 = client_nokey.post(f"/api/v1/workflows/{ctx_nokey.area_id}/hook/rotate-secret")
    assert res_503.status_code == 503


def test_poll_now_dispatches_once_and_deduplicates_second_call() -> None:
    client, ctx, _repo, gateway = _build_hooks_test_client(service_name="github")
    gateway.events_to_return = [
        {
            "event_id": "pr-42",
            "event_hash": "hash-pr-42",
            "payload": {
                "repo": "Crabe-Corp/AREA",
                "number": 42,
                "title": "MVP-11",
                "author": "lucas",
                "branch": "dev",
                "url": "https://github.com/Crabe-Corp/AREA/pull/42",
            },
        }
    ]

    first = client.post(f"/api/v1/workflows/{ctx.area_id}/hook/poll-now")
    assert first.status_code == 200
    f_body = first.json()
    assert f_body["status"] == "ok"
    assert f_body["events_fetched"] == 1
    assert f_body["events_dispatched"] == 1
    assert f_body["events_deduplicated"] == 0
    assert f_body["next_cursor"] == "cursor-42"

    second = client.post(f"/api/v1/workflows/{ctx.area_id}/hook/poll-now")
    assert second.status_code == 200
    s_body = second.json()
    assert s_body["events_fetched"] == 1
    assert s_body["events_dispatched"] == 0
    assert s_body["events_deduplicated"] == 1
    assert len(gateway.reaction_calls) == 1


def test_resolve_hook_params_defaults_and_overrides() -> None:
    # GitHub defaults to poll so new workflows work immediately without webhook setup
    assert _resolve_hook_params(
        TriggerSpec(service="github", action="pull_request_opened", config={"owner": "a", "repo": "b"})
    ) == ("poll", 60)

    # Explicit webhook override respected
    assert _resolve_hook_params(
        TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "a", "repo": "b"},
            trigger_type="webhook",
            poll_interval_sec=120,
        )
    ) == ("webhook", 120)

    # Schedule interval derives poll_interval_sec from config
    assert _resolve_hook_params(TriggerSpec(service="schedule", action="interval", config={"interval_sec": 45})) == (
        "poll",
        45,
    )

    # Schedule cron polls every 30s to never miss a minute boundary
    assert _resolve_hook_params(TriggerSpec(service="schedule", action="cron", config={"cron": "0 8 * * *"})) == (
        "poll",
        30,
    )
