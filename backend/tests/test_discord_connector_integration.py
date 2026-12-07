import asyncio
import json

import httpx
from fastapi.testclient import TestClient

from src.clients.connectors import ConnectorClient, ConnectorSettings, get_connector_client
from src.main import app


def test_connector_client_calls_discord_microservice_with_internal_token() -> None:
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
        if request.url.path == "/actions/new_message/poll":
            return httpx.Response(200, json={"events": [], "next_cursor": "123456789012345678"})
        if request.url.path == "/reactions/send_message/execute":
            return httpx.Response(200, json={"status": "success", "external_id": "987", "output": {}})
        return httpx.Response(200, json={"valid": True, "bot_id": "1", "username": "UserBot"})

    async def _run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
            connector = ConnectorClient(
                settings=ConnectorSettings(
                    svc_discord_url="http://svc_discord:8000",
                    internal_service_secret="shared-epsilon-secret",
                ),
                http_client=http_client,
            )

            verify_res = await connector.verify_credentials("discord", {"bot_token": "user-token"})
            assert verify_res["valid"] is True

            poll_res = await connector.poll_action(
                "discord",
                "new_message",
                credentials={"bot_token": "user-token"},
                config={"channel_id": "123456789012345678"},
            )
            assert poll_res["next_cursor"] == "123456789012345678"

            exec_res = await connector.execute_reaction(
                "discord",
                "send_message",
                credentials={"bot_token": "user-token"},
                config={"channel_id": "123456789012345678", "content": "Hello"},
            )
            assert exec_res["status"] == "success"

    asyncio.run(_run())
    assert len(calls) == 3
    assert all(token == "shared-epsilon-secret" for _, _, token, _ in calls)


def test_about_json_aggregates_live_discord_manifest() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/manifest"
        if request.url.host == "svc_discord":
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
        return httpx.Response(503, json={"detail": "offline"})

    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    mock_connector = ConnectorClient(
        settings=ConnectorSettings(svc_discord_url="http://svc_discord:8000"),
        http_client=mock_http,
    )
    app.dependency_overrides[get_connector_client] = lambda: mock_connector
    try:
        with TestClient(app) as client:
            response = client.get("/about.json")
        assert response.status_code == 200
        services_by_name = {svc["name"]: svc for svc in response.json()["server"]["services"]}
        assert "discord" in services_by_name
        discord = services_by_name["discord"]
        assert discord["actions"][0]["name"] == "new_message"
        assert discord["actions"][0]["description"] == "Live Discord trigger"
        assert discord["reactions"][0]["name"] == "send_message"
    finally:
        app.dependency_overrides.pop(get_connector_client, None)
