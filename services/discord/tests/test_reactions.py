import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src.config import get_settings
from src.main import create_app

CHANNEL_ID = "123456789012345678"


def _make_client(handler) -> TestClient:
    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    return TestClient(create_app(http_client=http_client))


@pytest.fixture(autouse=True)
def _clear_internal_secret(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("INTERNAL_SERVICE_SECRET", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_send_message_with_bot_token_and_embed() -> None:
    sent_payload: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == f"/api/v10/channels/{CHANNEL_ID}/messages"
        assert request.headers["Authorization"] == "Bot user-bot-token"
        sent_payload.update(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "id": "555555555555555555",
                "channel_id": CHANNEL_ID,
                "timestamp": "2026-12-07T10:30:00+00:00",
            },
        )

    with _make_client(handler) as client:
        response = client.post(
            "/reactions/send_message/execute",
            json={
                "credentials": {"bot_token": "user-bot-token"},
                "config": {
                    "channel_id": CHANNEL_ID,
                    "content": "Alert: build failed",
                    "embed_title": "CI Failure",
                    "embed_description": "Check logs on main",
                    "embed_color": "#FF0000",
                },
            },
        )

    assert response.status_code == 200
    assert sent_payload == {
        "content": "Alert: build failed",
        "embeds": [
            {
                "title": "CI Failure",
                "description": "Check logs on main",
                "color": 0xFF0000,
            }
        ],
    }
    assert response.json() == {
        "status": "success",
        "external_id": "555555555555555555",
        "output": {
            "message_id": "555555555555555555",
            "channel_id": CHANNEL_ID,
            "timestamp": "2026-12-07T10:30:00+00:00",
        },
    }


def test_send_message_with_user_webhook_url() -> None:
    called_url = ""

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called_url
        called_url = str(request.url)
        return httpx.Response(
            200,
            json={
                "id": "666666666666666666",
                "channel_id": CHANNEL_ID,
                "timestamp": "2026-12-07T10:31:00+00:00",
            },
        )

    webhook = "https://discord.com/api/webhooks/123456789012345678/abcDEF_123-xyz"
    with _make_client(handler) as client:
        response = client.post(
            "/reactions/send_message/execute",
            json={
                "credentials": {"webhook_url": webhook},
                "config": {"content": "Hello via user webhook"},
            },
        )

    assert response.status_code == 200
    assert called_url == f"{webhook}?wait=true"
    assert response.json()["external_id"] == "666666666666666666"


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://discord.com/api/webhooks/123456/token",
        "https://169.254.169.254/latest/meta-data/",
        "https://localhost:8080/api/webhooks/123456/token",
        "https://evil.example.com/api/webhooks/123456/token",
        "https://discord.com/api/v10/users/@me",
    ],
)
def test_send_message_blocks_ssrf_webhook_urls(bad_url: str) -> None:
    with _make_client(lambda _req: httpx.Response(200, json={})) as client:
        response = client.post(
            "/reactions/send_message/execute",
            json={
                "credentials": {"webhook_url": bad_url},
                "config": {"content": "test"},
            },
        )
    assert response.status_code == 422


def test_send_message_validation_errors_and_unknown_reaction() -> None:
    with _make_client(lambda _req: httpx.Response(200, json={})) as client:
        unknown = client.post(
            "/reactions/delete_channel/execute",
            json={"credentials": {"bot_token": "tok"}, "config": {"content": "hi"}},
        )
        assert unknown.status_code == 404

        empty_body = client.post(
            "/reactions/send_message/execute",
            json={"credentials": {"bot_token": "tok"}, "config": {"channel_id": CHANNEL_ID}},
        )
        assert empty_body.status_code == 422

        missing_channel = client.post(
            "/reactions/send_message/execute",
            json={"credentials": {"bot_token": "tok"}, "config": {"content": "hello"}},
        )
        assert missing_channel.status_code == 422
