import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src.config import get_settings
from src.main import create_app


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


def test_create_issue_reaction() -> None:
    sent: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/repos/Crabe-Corp/AREA/issues"
        assert request.headers["Authorization"] == "Bearer user-gh-token"
        sent.update(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            201,
            json={
                "id": 777,
                "number": 99,
                "title": "[CI] Build failed",
                "state": "open",
                "html_url": "https://github.com/Crabe-Corp/AREA/issues/99",
            },
        )

    with _make_client(handler) as client:
        response = client.post(
            "/reactions/create_issue/execute",
            json={
                "credentials": {"access_token": "user-gh-token"},
                "config": {
                    "owner": "Crabe-Corp",
                    "repo": "AREA",
                    "title": "[CI] Build failed",
                    "body": "Build #12 failed on main",
                    "labels": ["bug", "ci"],
                },
            },
        )

    assert response.status_code == 200
    assert sent == {
        "title": "[CI] Build failed",
        "body": "Build #12 failed on main",
        "labels": ["bug", "ci"],
    }
    assert response.json() == {
        "status": "success",
        "external_id": "777",
        "output": {
            "issue_number": 99,
            "issue_url": "https://github.com/Crabe-Corp/AREA/issues/99",
            "title": "[CI] Build failed",
            "state": "open",
        },
    }


def test_comment_pr_or_issue_reaction() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/repos/Crabe-Corp/AREA/issues/14/comments"
        assert json.loads(request.content.decode("utf-8")) == {"body": "LGTM!"}
        return httpx.Response(
            201,
            json={
                "id": 888,
                "html_url": "https://github.com/Crabe-Corp/AREA/pull/14#issuecomment-888",
            },
        )

    with _make_client(handler) as client:
        response = client.post(
            "/reactions/comment_pr_or_issue/execute",
            json={
                "credentials": {"access_token": "user-gh-token"},
                "config": {
                    "owner": "Crabe-Corp",
                    "repo": "AREA",
                    "number": 14,
                    "body": "LGTM!",
                },
            },
        )

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "external_id": "888",
        "output": {
            "comment_id": "888",
            "comment_url": "https://github.com/Crabe-Corp/AREA/pull/14#issuecomment-888",
        },
    }


def test_reactions_reject_path_traversal_and_unknown_reaction() -> None:
    with _make_client(lambda _req: httpx.Response(200, json={})) as client:
        traversal = client.post(
            "/reactions/create_issue/execute",
            json={
                "credentials": {"access_token": "tok"},
                "config": {"owner": "..", "repo": "AREA", "title": "bad"},
            },
        )
        assert traversal.status_code == 422

        unknown = client.post(
            "/reactions/delete_repo/execute",
            json={
                "credentials": {"access_token": "tok"},
                "config": {"owner": "Crabe-Corp", "repo": "AREA"},
            },
        )
        assert unknown.status_code == 404
