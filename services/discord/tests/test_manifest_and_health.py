import httpx
import pytest
from fastapi.testclient import TestClient

from src.config import get_settings
from src.main import create_app


def _make_app(handler) -> TestClient:
    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    return TestClient(create_app(http_client=http_client))


def test_health_endpoint() -> None:
    with _make_app(lambda _req: httpx.Response(200, json={})) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "discord", "version": "0.1.0"}


def test_manifest_exposes_action_and_reaction() -> None:
    with _make_app(lambda _req: httpx.Response(200, json={})) as client:
        response = client.get("/manifest")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "discord"
    assert data["auth_type"] == "api_key"
    assert [a["name"] for a in data["actions"]] == ["new_message"]
    assert set(data["actions"][0]["output_keys"]) == {
        "message_id",
        "content",
        "author",
        "channel_id",
        "created_at",
    }
    assert [r["name"] for r in data["reactions"]] == ["send_message"]


def test_internal_token_guard_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INTERNAL_SERVICE_SECRET", "super-internal-secret")
    get_settings.cache_clear()
    try:

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.headers["Authorization"] == "Bot user-bot-token"
            return httpx.Response(200, json={"id": "999999999999999999", "username": "AreaBot"})

        with _make_app(handler) as client:
            no_header = client.post(
                "/credentials/verify",
                json={"credentials": {"bot_token": "user-bot-token"}},
            )
            assert no_header.status_code == 401

            wrong_header = client.post(
                "/credentials/verify",
                headers={"X-Internal-Token": "wrong"},
                json={"credentials": {"bot_token": "user-bot-token"}},
            )
            assert wrong_header.status_code == 401

            ok = client.post(
                "/credentials/verify",
                headers={"X-Internal-Token": "super-internal-secret"},
                json={"credentials": {"bot_token": "user-bot-token"}},
            )
            assert ok.status_code == 200
            assert ok.json() == {"valid": True, "bot_id": "999999999999999999", "username": "AreaBot"}
    finally:
        get_settings.cache_clear()


def test_verify_credentials_rejects_invalid_user_token_without_leak(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INTERNAL_SERVICE_SECRET", raising=False)
    get_settings.cache_clear()
    try:
        secret_token = "user-invalid-token-xyz"

        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"message": "401: Unauthorized"})

        with _make_app(handler) as client:
            response = client.post(
                "/credentials/verify",
                json={"credentials": {"bot_token": secret_token}},
            )
        assert response.status_code == 401
        assert secret_token not in response.text
    finally:
        get_settings.cache_clear()
