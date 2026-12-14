import asyncio
import json

import httpx
from fastapi.testclient import TestClient

from src.clients.connectors import ConnectorClient, ConnectorSettings, get_connector_client
from src.main import app


def test_connector_client_calls_jenkins_microservice_with_internal_token() -> None:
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
        if request.url.path == "/actions/build_finished/poll":
            return httpx.Response(200, json={"events": [], "next_cursor": "42"})
        if request.url.path == "/reactions/trigger_job/execute":
            return httpx.Response(
                200,
                json={
                    "status": "success",
                    "external_id": "https://ci.example.com/queue/item/99/",
                    "output": {"job": "area-main"},
                },
            )
        return httpx.Response(200, json={"valid": True, "username": "ci-bot", "jenkins_version": "2.479.1"})

    creds = {"base_url": "https://ci.example.com", "username": "ci-bot", "api_token": "tok-123"}

    async def _run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
            connector = ConnectorClient(
                settings=ConnectorSettings(
                    svc_jenkins_url="http://svc_jenkins:8000",
                    internal_service_secret="shared-epsilon-secret",
                ),
                http_client=http_client,
            )

            verify_res = await connector.verify_credentials("jenkins", creds)
            assert verify_res["valid"] is True

            poll_res = await connector.poll_action(
                "jenkins",
                "build_finished",
                credentials=creds,
                config={"job": "area-main"},
            )
            assert poll_res["next_cursor"] == "42"

            exec_res = await connector.execute_reaction(
                "jenkins",
                "trigger_job",
                credentials=creds,
                config={"job": "area-main"},
            )
            assert exec_res["status"] == "success"

    asyncio.run(_run())
    assert len(calls) == 3
    assert all(token == "shared-epsilon-secret" for _, _, token, _ in calls)


def test_about_json_aggregates_live_jenkins_manifest() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/manifest"
        if request.url.host == "svc_jenkins":
            return httpx.Response(
                200,
                json={
                    "name": "jenkins",
                    "display_name": "Jenkins",
                    "auth_type": "api_key",
                    "actions": [{"name": "build_finished", "description": "Live Jenkins build trigger"}],
                    "reactions": [{"name": "trigger_job", "description": "Live Jenkins job trigger"}],
                },
            )
        return httpx.Response(503, json={"detail": "offline"})

    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    mock_connector = ConnectorClient(
        settings=ConnectorSettings(svc_jenkins_url="http://svc_jenkins:8000"),
        http_client=mock_http,
    )
    app.dependency_overrides[get_connector_client] = lambda: mock_connector
    try:
        with TestClient(app) as client:
            response = client.get("/about.json")
        assert response.status_code == 200
        services_by_name = {svc["name"]: svc for svc in response.json()["server"]["services"]}
        assert "jenkins" in services_by_name
        jenkins = services_by_name["jenkins"]
        assert jenkins["actions"][0]["name"] == "build_finished"
        assert jenkins["actions"][0]["description"] == "Live Jenkins build trigger"
        assert jenkins["reactions"][0]["name"] == "trigger_job"
    finally:
        app.dependency_overrides.pop(get_connector_client, None)
