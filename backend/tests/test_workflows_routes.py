import asyncio
from typing import Any
from uuid import UUID

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from src.clients.connectors import (
    ConnectorClient,
    ConnectorClientError,
    ConnectorSettings,
    get_connector_client,
)
from src.dependencies.auth import InMemoryCredentialProvider, get_credential_provider
from src.engine.policies import UserCredentialRecord
from src.main import app
from src.repositories.workflow_repository import InMemoryWorkflowRepository
from src.routes.workflows import get_workflow_repository

USER_A = UUID("11111111-1111-1111-1111-111111111111")
USER_B = UUID("22222222-2222-2222-2222-222222222222")


class FakeConnectorGateway:
    """Deterministic fake IConnectorGateway for HTTP route tests."""

    def __init__(self) -> None:
        self.healthy_services: set[str] = {"github", "discord", "notion", "google", "jenkins"}
        self.verify_results: dict[str, dict[str, Any]] = {
            "github": {"valid": True, "login": "octocat", "scopes": ["repo"]},
            "discord": {"valid": True, "bot_id": "1", "username": "AreaBot"},
            "notion": {"valid": True, "workspace": "CrabeCorp"},
        }
        self.executed_calls: list[dict[str, Any]] = []

    async def check_health(self, service_name: str) -> bool:
        return service_name in self.healthy_services

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        return None

    async def verify_credentials(
        self,
        service_name: str,
        credentials: dict[str, Any],
    ) -> dict[str, Any]:
        return self.verify_results.get(service_name, {"valid": True})

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        self.executed_calls.append(
            {
                "service": service_name,
                "reaction": reaction_name,
                "config": config,
                "timeout_sec": timeout_sec,
            }
        )
        if service_name == "discord" and reaction_name == "send_message":
            return {
                "status": "success",
                "output": {
                    "message_id": f"msg_{len(self.executed_calls)}",
                    "channel_id": config.get("channel_id", ""),
                    "timestamp": "2026-12-07T12:00:00+00:00",
                },
            }
        if service_name == "github" and reaction_name == "comment_pr_or_issue":
            return {
                "status": "success",
                "output": {
                    "comment_id": f"cmt_{len(self.executed_calls)}",
                    "comment_url": "https://github.com/Crabe-Corp/AREA/pull/42#issuecomment-1",
                },
            }
        return {"status": "success", "output": {"ok": True}}


@pytest.fixture()
def route_env() -> dict[str, Any]:
    repo = InMemoryWorkflowRepository()
    connectors = FakeConnectorGateway()
    creds = InMemoryCredentialProvider()

    app.dependency_overrides[get_workflow_repository] = lambda: repo
    app.dependency_overrides[get_connector_client] = lambda: connectors
    app.dependency_overrides[get_credential_provider] = lambda: creds
    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "repo": repo,
                "connectors": connectors,
                "creds": creds,
            }
    finally:
        app.dependency_overrides.pop(get_workflow_repository, None)
        app.dependency_overrides.pop(get_connector_client, None)
        app.dependency_overrides.pop(get_credential_provider, None)


def _github_to_discord_payload(*, enabled: bool) -> dict[str, Any]:
    return {
        "name": "GitHub PR -> Discord",
        "description": "Notify Discord when a PR opens on main",
        "enabled": enabled,
        "trigger": {
            "service": "github",
            "action": "pull_request_opened",
            "config": {"owner": "Crabe-Corp", "repo": "AREA"},
        },
        "condition": {
            "field": "trigger.branch",
            "operator": "eq",
            "value": "main",
            "then_reactions": [
                {
                    "id": "notify_discord",
                    "service": "discord",
                    "reaction": "send_message",
                    "config": {
                        "channel_id": "123456789012345678",
                        "content": "New PR #{{ trigger.number }}: {{ trigger.title }}",
                    },
                }
            ],
            "else_reactions": [],
        },
        "reactions": [],
    }


def _connect_github_and_discord(creds: InMemoryCredentialProvider, user_id: UUID) -> None:
    creds.set_credentials(
        user_id,
        UserCredentialRecord(
            service="github",
            credentials={"access_token": SecretStr("gho_secret_token_12345")},
            scopes=["repo"],
        ),
    )
    creds.set_credentials(
        user_id,
        UserCredentialRecord(
            service="discord",
            credentials={"bot_token": SecretStr("discord_bot_secret_98765")},
        ),
    )


def test_create_draft_without_tokens_succeeds(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=False),
        headers={"X-User-Id": str(USER_A)},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["enabled"] is False
    assert body["user_id"] == str(USER_A)
    assert body["condition"]["then_reactions"][0]["id"] == "notify_discord"


def test_create_enabled_without_tokens_blocked_422(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=True),
        headers={"X-User-Id": str(USER_A)},
    )
    assert res.status_code == 422
    report = res.json()
    assert report["ok"] is False
    cred_errors = [err for err in report["blocking_errors"] if err["code"] == "CREDENTIAL_MISSING"]
    assert len(cred_errors) >= 1
    assert all(err["node_id"] is not None for err in cred_errors)
    assert all(err["action_hint"] == "connect_service" for err in cred_errors)


def test_draft_preflight_route_not_shadowed_by_uuid_param(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    res_static = client.post(
        "/api/v1/workflows/preflight?verify_live=false",
        json=_github_to_discord_payload(enabled=False),
        headers={"X-User-Id": str(USER_A)},
    )
    assert res_static.status_code == 200
    assert res_static.json()["ok"] is True

    res_live = client.post(
        "/api/v1/workflows/preflight?verify_live=true",
        json=_github_to_discord_payload(enabled=True),
        headers={"X-User-Id": str(USER_A)},
    )
    assert res_live.status_code == 200
    assert res_live.json()["ok"] is False


def test_toggle_blocks_until_tokens_connected_then_enables(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    creds: InMemoryCredentialProvider = route_env["creds"]

    create_res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=False),
        headers={"X-User-Id": str(USER_A)},
    )
    assert create_res.status_code == 201
    wf_id = create_res.json()["id"]

    # Toggle False -> True without tokens must fail with 422
    fail_toggle = client.post(
        f"/api/v1/workflows/{wf_id}/toggle",
        headers={"X-User-Id": str(USER_A)},
    )
    assert fail_toggle.status_code == 422
    assert any(err["code"] == "CREDENTIAL_MISSING" for err in fail_toggle.json()["blocking_errors"])

    # Connect tokens and toggle again -> 200 enabled=True
    _connect_github_and_discord(creds, USER_A)
    ok_toggle = client.post(
        f"/api/v1/workflows/{wf_id}/toggle",
        headers={"X-User-Id": str(USER_A)},
    )
    assert ok_toggle.status_code == 200
    assert ok_toggle.json()["enabled"] is True

    # Toggle True -> False disables immediately
    off_toggle = client.post(
        f"/api/v1/workflows/{wf_id}/toggle",
        headers={"X-User-Id": str(USER_A)},
    )
    assert off_toggle.status_code == 200
    assert off_toggle.json()["enabled"] is False


def test_patch_active_workflow_adding_unauthenticated_service_blocked(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    creds: InMemoryCredentialProvider = route_env["creds"]
    _connect_github_and_discord(creds, USER_A)

    create_res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=True),
        headers={"X-User-Id": str(USER_A)},
    )
    assert create_res.status_code == 201
    wf_id = create_res.json()["id"]

    patch_res = client.patch(
        f"/api/v1/workflows/{wf_id}",
        json={
            "reactions": [
                {
                    "id": "notion_step",
                    "service": "notion",
                    "reaction": "create_database_item",
                    "config": {
                        "database_id": "db_123",
                        "title": "PR {{ trigger.title }}",
                    },
                }
            ]
        },
        headers={"X-User-Id": str(USER_A)},
    )
    assert patch_res.status_code == 422
    errors = patch_res.json()["blocking_errors"]
    assert any(
        err["code"] == "CREDENTIAL_MISSING"
        and err["service"] == "notion"
        and err["action_hint"] == "connect_service"
        for err in errors
    )


def test_anti_idor_user_b_receives_404_on_all_user_a_routes(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    create_res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=False),
        headers={"X-User-Id": str(USER_A)},
    )
    assert create_res.status_code == 201
    wf_id = create_res.json()["id"]

    headers_b = {"X-User-Id": str(USER_B)}
    assert client.get("/api/v1/workflows", headers=headers_b).json() == []
    assert client.get(f"/api/v1/workflows/{wf_id}", headers=headers_b).status_code == 404
    assert (
        client.patch(f"/api/v1/workflows/{wf_id}", json={"name": "Hijacked"}, headers=headers_b).status_code
        == 404
    )
    assert client.delete(f"/api/v1/workflows/{wf_id}", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/workflows/{wf_id}/toggle", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/workflows/{wf_id}/preflight", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/workflows/{wf_id}/dry-run", json={}, headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/workflows/{wf_id}/execute", json={}, headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/workflows/{wf_id}/logs", headers=headers_b).status_code == 404

    # Malformed X-User-Id returns 401
    assert client.get("/api/v1/workflows", headers={"X-User-Id": "not-a-uuid"}).status_code == 401


def test_dry_run_skips_connectors_and_does_not_write_logs(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    connectors: FakeConnectorGateway = route_env["connectors"]

    create_res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=False),
        headers={"X-User-Id": str(USER_A)},
    )
    wf_id = create_res.json()["id"]

    dry_res = client.post(
        f"/api/v1/workflows/{wf_id}/dry-run",
        json={
            "trigger_payload": {
                "repo": "Crabe-Corp/AREA",
                "number": 42,
                "title": "MVP-04 Engine",
                "author": "crabe",
                "branch": "main",
                "url": "https://github.com/Crabe-Corp/AREA/pull/42",
            }
        },
        headers={"X-User-Id": str(USER_A)},
    )
    assert dry_res.status_code == 200
    body = dry_res.json()
    assert body["dry_run"] is True
    assert body["log_id"] is None
    assert body["status"] == "success"
    assert connectors.executed_calls == []

    logs_res = client.get(f"/api/v1/workflows/{wf_id}/logs", headers={"X-User-Id": str(USER_A)})
    assert logs_res.status_code == 200
    assert logs_res.json() == []


def test_execute_multi_node_and_paginate_logs(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    connectors: FakeConnectorGateway = route_env["connectors"]
    creds: InMemoryCredentialProvider = route_env["creds"]
    _connect_github_and_discord(creds, USER_A)

    create_res = client.post(
        "/api/v1/workflows",
        json=_github_to_discord_payload(enabled=True),
        headers={"X-User-Id": str(USER_A)},
    )
    assert create_res.status_code == 201
    wf_id = create_res.json()["id"]

    payload_1 = {
        "trigger_payload": {
            "repo": "Crabe-Corp/AREA",
            "number": 101,
            "title": "First PR",
            "author": "alice",
            "branch": "main",
            "url": "https://github.com/Crabe-Corp/AREA/pull/101",
        },
        "idempotency_key": "exec-run-1",
    }
    payload_2 = {
        "trigger_payload": {
            "repo": "Crabe-Corp/AREA",
            "number": 102,
            "title": "Second PR",
            "author": "bob",
            "branch": "feature/no-match",
            "url": "https://github.com/Crabe-Corp/AREA/pull/102",
        },
        "idempotency_key": "exec-run-2",
    }

    run_1 = client.post(
        f"/api/v1/workflows/{wf_id}/execute",
        json=payload_1,
        headers={"X-User-Id": str(USER_A)},
    )
    assert run_1.status_code == 200
    body_1 = run_1.json()
    assert body_1["status"] == "success"
    assert body_1["log_id"] == 1
    assert len(connectors.executed_calls) == 1
    assert connectors.executed_calls[0]["config"]["content"] == "New PR #101: First PR"

    run_2 = client.post(
        f"/api/v1/workflows/{wf_id}/execute",
        json=payload_2,
        headers={"X-User-Id": str(USER_A)},
    )
    assert run_2.status_code == 200
    body_2 = run_2.json()
    assert body_2["status"] == "skipped"
    assert body_2["log_id"] == 2
    assert len(connectors.executed_calls) == 1  # Else branch was empty -> no Discord call

    # Cursor pagination: limit=1 returns newest first (id=2), then before_id=2 returns id=1
    page_1 = client.get(
        f"/api/v1/workflows/{wf_id}/logs?limit=1",
        headers={"X-User-Id": str(USER_A)},
    )
    assert page_1.status_code == 200
    logs_1 = page_1.json()
    assert len(logs_1) == 1
    assert logs_1[0]["id"] == 2
    assert logs_1[0]["status"] == "skipped"

    page_2 = client.get(
        f"/api/v1/workflows/{wf_id}/logs?limit=1&before_id={logs_1[0]['id']}",
        headers={"X-User-Id": str(USER_A)},
    )
    assert page_2.status_code == 200
    logs_2 = page_2.json()
    assert len(logs_2) == 1
    assert logs_2[0]["id"] == 1
    assert logs_2[0]["status"] == "success"


def test_schedule_cron_to_discord_preflight_requires_only_discord_token(route_env: dict[str, Any]) -> None:
    client: TestClient = route_env["client"]
    creds: InMemoryCredentialProvider = route_env["creds"]

    # Connect ONLY Discord (no schedule credentials, no GitHub credentials)
    creds.set_credentials(
        USER_A,
        UserCredentialRecord(
            service="discord",
            credentials={"bot_token": SecretStr("discord_bot_secret_only")},
        ),
    )

    schedule_payload = {
        "name": "Weekday Standup Reminder",
        "description": "Send a weekday reminder to Discord",
        "enabled": True,
        "trigger": {
            "service": "schedule",
            "action": "cron",
            "config": {"cron": "0 9 * * 1-5"},
        },
        "reactions": [
            {
                "service": "discord",
                "reaction": "send_message",
                "config": {
                    "channel_id": "123456789012345678",
                    "content": "Standup time ({{ trigger.triggered_at }})!",
                },
            }
        ],
    }

    preflight_res = client.post(
        "/api/v1/workflows/preflight?verify_live=true",
        json=schedule_payload,
        headers={"X-User-Id": str(USER_A)},
    )
    assert preflight_res.status_code == 200
    assert preflight_res.json()["ok"] is True

    create_res = client.post(
        "/api/v1/workflows",
        json=schedule_payload,
        headers={"X-User-Id": str(USER_A)},
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["enabled"] is True
    assert created["reactions"][0]["id"] == "step_1"


def test_connector_client_retry_after_health_and_aclose() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/reactions/send_message/execute":
            return httpx.Response(
                429,
                headers={"Retry-After": "12.5"},
                json={"detail": "Rate limited"},
            )
        return httpx.Response(503, headers={"Retry-After": "3"}, json={"detail": "Unavailable"})

    async def _run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as injected:
            client = ConnectorClient(
                settings=ConnectorSettings(svc_discord_url="http://svc_discord:8000"),
                http_client=injected,
            )
            assert await client.check_health("discord") is True
            assert await client.check_health("unknown_service") is False

            with pytest.raises(ConnectorClientError) as exc_info:
                await client.execute_reaction(
                    "discord",
                    "send_message",
                    credentials={"bot_token": "tok"},
                    config={"channel_id": "123456789012345678", "content": "hi"},
                    timeout_sec=2.0,
                )
            assert exc_info.value.status_code == 429
            assert exc_info.value.retry_after == 12.5

            # aclose must never close an externally injected client
            await client.aclose()
            assert not injected.is_closed

    asyncio.run(_run())
