import httpx
import pytest
from fastapi.testclient import TestClient

from src.config import get_settings
from src.main import create_app


def _make_client(handler) -> TestClient:
    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    return TestClient(create_app(http_client=http_client))


def test_health_endpoint() -> None:
    with _make_client(lambda _req: httpx.Response(200, json={})) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "github", "version": "0.1.0"}


def test_manifest_exposes_two_actions_and_two_reactions() -> None:
    with _make_client(lambda _req: httpx.Response(200, json={})) as client:
        response = client.get("/manifest")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "github"
    assert data["auth_type"] == "oauth2"
    assert [a["name"] for a in data["actions"]] == ["pull_request_opened", "issue_created"]
    expected_keys = {"repo", "number", "title", "author", "branch", "url"}
    for action in data["actions"]:
        assert set(action["output_keys"]) == expected_keys
    assert [r["name"] for r in data["reactions"]] == ["create_issue", "comment_pr_or_issue"]


def test_internal_token_guard_and_credentials_verify(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INTERNAL_SERVICE_SECRET", "epsilon-secret")
    get_settings.cache_clear()
    try:

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.path == "/user"
            assert request.headers["Authorization"] == "Bearer gho_user_token"
            return httpx.Response(
                200,
                headers={"X-OAuth-Scopes": "repo, read:user"},
                json={"id": 42, "login": "octocat"},
            )

        with _make_client(handler) as client:
            no_header = client.post(
                "/credentials/verify",
                json={"credentials": {"access_token": "gho_user_token"}},
            )
            assert no_header.status_code == 401

            ok = client.post(
                "/credentials/verify",
                headers={"X-Internal-Token": "epsilon-secret"},
                json={"credentials": {"access_token": "gho_user_token"}},
            )
            assert ok.status_code == 200
            assert ok.json() == {
                "valid": True,
                "user_id": "42",
                "login": "octocat",
                "scopes": ["repo", "read:user"],
            }
    finally:
        get_settings.cache_clear()


def test_verify_credentials_rejects_bad_token_without_leak(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INTERNAL_SERVICE_SECRET", raising=False)
    get_settings.cache_clear()
    try:
        secret = "gho_super_secret_invalid"

        with _make_client(lambda _req: httpx.Response(401, json={"message": "Bad credentials"})) as client:
            response = client.post("/credentials/verify", json={"credentials": {"access_token": secret}})
        assert response.status_code == 401
        assert secret not in response.text
    finally:
        get_settings.cache_clear()
