import asyncio
import json

import httpx
from fastapi.testclient import TestClient

from src.clients.connectors import ConnectorClient, ConnectorSettings, get_connector_client
from src.main import app


def test_connector_client_calls_github_microservice_with_internal_token() -> None:
    calls: list[tuple[str, str, str | None, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8")) if request.content else {}
        calls.append(
            (
                request.method,
                str(request.url),
                request.headers.get("X-Internal-Token"),
                body,
            )
        )
        if request.url.path == "/actions/pull_request_opened/poll":
            return httpx.Response(200, json={"events": [], "next_cursor": "2026-12-07T12:00:00Z|1:abc"})
        if request.url.path == "/reactions/create_issue/execute":
            return httpx.Response(200, json={"status": "success", "external_id": "77", "output": {}})
        if request.url.path == "/webhooks/parse":
            return httpx.Response(200, json={"handled": True, "action": "pull_request_opened", "event": None})
        return httpx.Response(200, json={"valid": True, "user_id": "1", "login": "octocat", "scopes": ["repo"]})

    async def _run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
            connector = ConnectorClient(
                settings=ConnectorSettings(
                    svc_github_url="http://svc_github:8000",
                    internal_service_secret="shared-epsilon-secret",
                ),
                http_client=http_client,
            )

            verify_res = await connector.verify_credentials("github", {"access_token": "gho_user"})
            assert verify_res["login"] == "octocat"

            poll_res = await connector.poll_action(
                "github",
                "pull_request_opened",
                credentials={"access_token": "gho_user"},
                config={"owner": "Crabe-Corp", "repo": "AREA"},
            )
            assert poll_res["next_cursor"] == "2026-12-07T12:00:00Z|1:abc"

            exec_res = await connector.execute_reaction(
                "github",
                "create_issue",
                credentials={"access_token": "gho_user"},
                config={"owner": "Crabe-Corp", "repo": "AREA", "title": "Bug"},
            )
            assert exec_res["status"] == "success"

            wh_res = await connector.parse_github_webhook(
                raw_body="{}",
                signature_256="sha256=deadbeef",
                event_type="pull_request",
                webhook_secret="hook-secret",
                delivery_id="d-1",
            )
            assert wh_res["handled"] is True

    asyncio.run(_run())
    assert len(calls) == 4
    assert all(token == "shared-epsilon-secret" for _, _, token, _ in calls)


def test_about_json_aggregates_live_github_and_discord_manifests() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/manifest"
        if request.url.host == "svc_github":
            return httpx.Response(
                200,
                json={
                    "name": "github",
                    "display_name": "GitHub",
                    "auth_type": "oauth2",
                    "actions": [
                        {"name": "pull_request_opened", "description": "Live GitHub PR trigger"},
                        {"name": "issue_created", "description": "Live GitHub Issue trigger"},
                    ],
                    "reactions": [
                        {"name": "create_issue", "description": "Create issue"},
                        {"name": "comment_pr_or_issue", "description": "Comment PR/issue"},
                    ],
                },
            )
        return httpx.Response(
            200,
            json={
                "name": "discord",
                "display_name": "Discord",
                "auth_type": "api_key",
                "actions": [{"name": "new_message", "description": "Live Discord trigger"}],
                "reactions": [{"name": "send_message", "description": "Live Discord reaction"}],
            },
        )

    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    mock_connector = ConnectorClient(
        settings=ConnectorSettings(
            svc_discord_url="http://svc_discord:8000",
            svc_github_url="http://svc_github:8000",
        ),
        http_client=mock_http,
    )
    app.dependency_overrides[get_connector_client] = lambda: mock_connector
    try:
        with TestClient(app) as client:
            response = client.get("/about.json")
        assert response.status_code == 200
        services_by_name = {svc["name"]: svc for svc in response.json()["server"]["services"]}
        assert {"discord", "github", "schedule"} <= set(services_by_name)
        assert [a["name"] for a in services_by_name["github"]["actions"]] == [
            "pull_request_opened",
            "issue_created",
        ]
        assert [r["name"] for r in services_by_name["github"]["reactions"]] == [
            "create_issue",
            "comment_pr_or_issue",
        ]
    finally:
        app.dependency_overrides.pop(get_connector_client, None)
