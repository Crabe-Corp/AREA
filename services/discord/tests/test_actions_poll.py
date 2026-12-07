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


def test_poll_bootstrap_sets_cursor_without_replaying_history() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/api/v10/channels/{CHANNEL_ID}/messages"
        assert request.headers["Authorization"] == "Bot user-token-1"
        return httpx.Response(
            200,
            json=[
                {
                    "id": "200000000000000002",
                    "channel_id": CHANNEL_ID,
                    "content": "newer",
                    "timestamp": "2026-12-07T10:02:00+00:00",
                    "author": {"id": "1", "username": "alice", "bot": False},
                },
                {
                    "id": "200000000000000001",
                    "channel_id": CHANNEL_ID,
                    "content": "older",
                    "timestamp": "2026-12-07T10:01:00+00:00",
                    "author": {"id": "1", "username": "alice", "bot": False},
                },
            ],
        )

    with _make_client(handler) as client:
        response = client.post(
            "/actions/new_message/poll",
            json={
                "credentials": {"bot_token": "user-token-1"},
                "config": {"channel_id": CHANNEL_ID, "bootstrap_latest": True},
                "cursor": None,
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["events"] == []
    assert body["next_cursor"] == "200000000000000002"
    assert body["last_event_hash"] is not None


def test_poll_filters_prefix_keyword_and_bots_in_chronological_order() -> None:
    captured_params: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_params.update(dict(request.url.params))
        return httpx.Response(
            200,
            json=[
                {
                    "id": "300000000000000004",
                    "channel_id": CHANNEL_ID,
                    "content": "!deploy prod now",
                    "timestamp": "2026-12-07T10:04:00+00:00",
                    "author": {"id": "2", "username": "bob", "bot": False},
                },
                {
                    "id": "300000000000000003",
                    "channel_id": CHANNEL_ID,
                    "content": "!deploy prod (from bot)",
                    "timestamp": "2026-12-07T10:03:00+00:00",
                    "author": {"id": "9", "username": "ci-bot", "bot": True},
                },
                {
                    "id": "300000000000000002",
                    "channel_id": CHANNEL_ID,
                    "content": "!deploy staging",
                    "timestamp": "2026-12-07T10:02:00+00:00",
                    "author": {"id": "1", "username": "alice", "bot": False},
                },
                {
                    "id": "300000000000000001",
                    "channel_id": CHANNEL_ID,
                    "content": "!deploy PROD first",
                    "timestamp": "2026-12-07T10:01:00+00:00",
                    "author": {"id": "1", "username": "alice", "bot": False},
                },
            ],
        )

    with _make_client(handler) as client:
        response = client.post(
            "/actions/new_message/poll",
            json={
                "credentials": {"bot_token": "user-token-2"},
                "config": {
                    "channel_id": CHANNEL_ID,
                    "prefix": "!deploy",
                    "keyword": "prod",
                    "ignore_bots": True,
                },
                "cursor": "300000000000000000",
            },
        )

    assert response.status_code == 200
    assert captured_params["after"] == "300000000000000000"
    body = response.json()
    assert body["next_cursor"] == "300000000000000004"
    assert [ev["event_id"] for ev in body["events"]] == [
        "300000000000000001",
        "300000000000000004",
    ]
    assert body["events"][0]["payload"] == {
        "message_id": "300000000000000001",
        "content": "!deploy PROD first",
        "author": "alice",
        "channel_id": CHANNEL_ID,
        "created_at": "2026-12-07T10:01:00+00:00",
    }


def test_poll_unknown_action_and_rate_limit_error() -> None:
    def rate_limit_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "2.5"}, json={"message": "Too many requests"})

    with _make_client(rate_limit_handler) as client:
        not_found = client.post(
            "/actions/unknown_action/poll",
            json={"credentials": {"bot_token": "tok"}, "config": {"channel_id": CHANNEL_ID}},
        )
        assert not_found.status_code == 404

        rate_limited = client.post(
            "/actions/new_message/poll",
            json={"credentials": {"bot_token": "tok"}, "config": {"channel_id": CHANNEL_ID}},
        )
        assert rate_limited.status_code == 429
        assert rate_limited.headers["Retry-After"] == "2.5"
