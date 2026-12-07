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


def test_poll_pull_requests_bootstrap_and_incremental_dedup() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/repos/Crabe-Corp/AREA/pulls"
        assert request.headers["Authorization"] == "Bearer user-gh-token"
        return httpx.Response(
            200,
            json=[
                {
                    "id": 102,
                    "number": 15,
                    "title": "Add GitHub connector",
                    "updated_at": "2026-12-07T12:05:00Z",
                    "html_url": "https://github.com/Crabe-Corp/AREA/pull/15",
                    "user": {"login": "LucasLhomme"},
                    "head": {"ref": "feature/backend/MVP-12", "sha": "sha_new"},
                    "base": {"ref": "dev"},
                },
                {
                    "id": 101,
                    "number": 14,
                    "title": "Add Discord connector",
                    "updated_at": "2026-12-07T11:55:00Z",
                    "html_url": "https://github.com/Crabe-Corp/AREA/pull/14",
                    "user": {"login": "LucasLhomme"},
                    "head": {"ref": "feature/backend/MVP-13", "sha": "sha_old"},
                    "base": {"ref": "dev"},
                },
            ],
        )

    with _make_client(handler) as client:
        bootstrap = client.post(
            "/actions/pull_request_opened/poll",
            json={
                "credentials": {"access_token": "user-gh-token"},
                "config": {"owner": "Crabe-Corp", "repo": "AREA", "bootstrap_latest": True},
                "cursor": None,
            },
        )
        assert bootstrap.status_code == 200
        assert bootstrap.json()["events"] == []
        assert bootstrap.json()["next_cursor"] == "2026-12-07T12:05:00Z|102:sha_new"

        incremental = client.post(
            "/actions/pull_request_opened/poll",
            json={
                "credentials": {"access_token": "user-gh-token"},
                "config": {"owner": "Crabe-Corp", "repo": "AREA"},
                "cursor": "2026-12-07T11:55:00Z|101:sha_old",
            },
        )

    assert incremental.status_code == 200
    body = incremental.json()
    assert len(body["events"]) == 1
    assert body["events"][0]["event_id"] == "102:sha_new"
    assert body["events"][0]["payload"] == {
        "repo": "Crabe-Corp/AREA",
        "number": 15,
        "title": "Add GitHub connector",
        "author": "LucasLhomme",
        "branch": "feature/backend/MVP-12",
        "url": "https://github.com/Crabe-Corp/AREA/pull/15",
    }


def test_poll_issues_excludes_pull_requests_and_normalizes_keys() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/repos/Crabe-Corp/AREA/issues"
        assert request.url.params["labels"] == "bug"
        return httpx.Response(
            200,
            json=[
                {
                    "id": 502,
                    "number": 21,
                    "title": "PR returned by /issues",
                    "created_at": "2026-12-07T12:10:00Z",
                    "html_url": "https://github.com/Crabe-Corp/AREA/pull/21",
                    "user": {"login": "alice"},
                    "pull_request": {"url": "https://api.github.com/repos/Crabe-Corp/AREA/pulls/21"},
                },
                {
                    "id": 501,
                    "number": 20,
                    "title": "Fix bug in engine",
                    "created_at": "2026-12-07T12:08:00Z",
                    "html_url": "https://github.com/Crabe-Corp/AREA/issues/20",
                    "user": {"login": "bob"},
                },
            ],
        )

    with _make_client(handler) as client:
        response = client.post(
            "/actions/issue_created/poll",
            json={
                "credentials": {"access_token": "user-gh-token"},
                "config": {
                    "owner": "Crabe-Corp",
                    "repo": "AREA",
                    "label": "bug",
                    "bootstrap_latest": False,
                },
                "cursor": None,
            },
        )

    assert response.status_code == 200
    events = response.json()["events"]
    assert len(events) == 1
    assert events[0]["payload"] == {
        "repo": "Crabe-Corp/AREA",
        "number": 20,
        "title": "Fix bug in engine",
        "author": "bob",
        "branch": "",
        "url": "https://github.com/Crabe-Corp/AREA/issues/20",
    }


def test_poll_unknown_action_and_rate_limit() -> None:
    def rate_limit_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0", "Retry-After": "60"},
            json={"message": "API rate limit exceeded"},
        )

    with _make_client(rate_limit_handler) as client:
        not_found = client.post(
            "/actions/unknown/poll",
            json={"credentials": {"access_token": "tok"}, "config": {"owner": "a", "repo": "b"}},
        )
        assert not_found.status_code == 404

        limited = client.post(
            "/actions/pull_request_opened/poll",
            json={"credentials": {"access_token": "tok"}, "config": {"owner": "a", "repo": "b"}},
        )
        assert limited.status_code == 429
        assert limited.headers["Retry-After"] == "60"
