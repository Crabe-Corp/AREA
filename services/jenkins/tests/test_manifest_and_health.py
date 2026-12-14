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
    assert response.json() == {"status": "ok", "service": "jenkins", "version": "0.1.0"}


def test_manifest_exposes_actions_and_reaction() -> None:
    with _make_app(lambda _req: httpx.Response(200, json={})) as client:
        response = client.get("/manifest")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "jenkins"
    assert data["auth_type"] == "api_key"
    assert [a["name"] for a in data["actions"]] == [
        "build_finished",
        "build_failed",
        "build_unstable",
        "build_started",
        "deployment_started",
    ]
    assert set(data["actions"][0]["output_keys"]) == {"job", "build_number", "status", "duration", "url"}
    assert [r["name"] for r in data["reactions"]] == [
        "trigger_job",
        "stop_build",
        "get_build_log",
        "disable_job",
        "enable_job",
    ]


def test_internal_token_guard_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INTERNAL_SERVICE_SECRET", "super-internal-secret")
    get_settings.cache_clear()
    try:

        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"mode": "NORMAL"}, headers={"X-Jenkins": "2.479.1"})

        body = {
            "credentials": {
                "base_url": "https://ci.example.com",
                "username": "ci-bot",
                "api_token": "secret-jenkins-token",
            }
        }
        with _make_app(handler) as client:
            assert client.post("/credentials/verify", json=body).status_code == 401
            assert (
                client.post(
                    "/credentials/verify",
                    headers={"X-Internal-Token": "wrong"},
                    json=body,
                ).status_code
                == 401
            )
            ok = client.post(
                "/credentials/verify",
                headers={"X-Internal-Token": "super-internal-secret"},
                json=body,
            )
            assert ok.status_code == 200
            assert ok.json() == {"valid": True, "username": "ci-bot", "jenkins_version": "2.479.1"}
    finally:
        get_settings.cache_clear()


def test_verify_credentials_rejects_invalid_token_without_leak(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INTERNAL_SERVICE_SECRET", raising=False)
    get_settings.cache_clear()
    try:
        secret_token = "user-invalid-jenkins-token-xyz"
        with _make_app(lambda _req: httpx.Response(401, text="Unauthorized")) as client:
            response = client.post(
                "/credentials/verify",
                json={
                    "credentials": {
                        "base_url": "https://ci.example.com",
                        "username": "ci-bot",
                        "api_token": secret_token,
                    }
                },
            )
        assert response.status_code == 401
        assert secret_token not in response.text
    finally:
        get_settings.cache_clear()
