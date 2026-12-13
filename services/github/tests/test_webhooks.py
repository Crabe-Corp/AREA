import hashlib
import hmac
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src.config import get_settings
from src.main import create_app


def _make_client() -> TestClient:
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _req: httpx.Response(200, json={})))
    return TestClient(create_app(http_client=http_client))


def _sign(raw_body: str, secret: str) -> str:
    digest = hmac.new(secret.encode(), raw_body.encode(), hashlib.sha256).hexdigest()
    return f"sha256={digest}"


@pytest.fixture(autouse=True)
def _clear_internal_secret(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("INTERNAL_SERVICE_SECRET", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_webhook_rejects_missing_or_invalid_signature() -> None:
    raw = json.dumps({"zen": "Keep it logically awesome."})
    with _make_client() as client:
        missing = client.post(
            "/webhooks/parse",
            json={
                "raw_body": raw,
                "signature_256": None,
                "event_type": "ping",
                "webhook_secret": "hook-secret",
            },
        )
        assert missing.status_code == 401

        tampered = client.post(
            "/webhooks/parse",
            json={
                "raw_body": raw,
                "signature_256": _sign(raw, "wrong-secret"),
                "event_type": "ping",
                "webhook_secret": "hook-secret",
            },
        )
        assert tampered.status_code == 401


def test_webhook_parses_ping_pr_and_issue_events() -> None:
    secret = "user-hook-secret"
    ping_raw = json.dumps({"zen": "Responsive is better than fast."})
    pr_raw = json.dumps(
        {
            "action": "opened",
            "repository": {"full_name": "Crabe-Corp/AREA"},
            "pull_request": {
                "id": 900,
                "number": 42,
                "title": "feat: add github webhook",
                "html_url": "https://github.com/Crabe-Corp/AREA/pull/42",
                "user": {"login": "LucasLhomme"},
                "head": {"ref": "feature/backend/MVP-12", "sha": "abc123"},
            },
        }
    )
    issue_raw = json.dumps(
        {
            "action": "labeled",
            "repository": {"full_name": "Crabe-Corp/AREA"},
            "issue": {
                "id": 901,
                "number": 43,
                "title": "CI failure on main",
                "html_url": "https://github.com/Crabe-Corp/AREA/issues/43",
                "user": {"login": "jobirck"},
            },
        }
    )

    with _make_client() as client:
        ping = client.post(
            "/webhooks/parse",
            json={
                "raw_body": ping_raw,
                "signature_256": _sign(ping_raw, secret),
                "event_type": "ping",
                "webhook_secret": secret,
            },
        )
        assert ping.status_code == 200
        assert ping.json()["handled"] is True

        pr = client.post(
            "/webhooks/parse",
            json={
                "raw_body": pr_raw,
                "signature_256": _sign(pr_raw, secret),
                "event_type": "pull_request",
                "delivery_id": "deliv-pr-1",
                "webhook_secret": secret,
            },
        )
        assert pr.status_code == 200
        pr_body = pr.json()
        assert pr_body["handled"] is True
        assert pr_body["action"] == "pull_request_opened"
        assert pr_body["event"]["event_id"] == "deliv-pr-1"
        assert pr_body["event"]["payload"]["branch"] == "feature/backend/MVP-12"

        issue = client.post(
            "/webhooks/parse",
            json={
                "raw_body": issue_raw,
                "signature_256": _sign(issue_raw, secret),
                "event_type": "issues",
                "delivery_id": "deliv-issue-1",
                "webhook_secret": secret,
            },
        )
        assert issue.status_code == 200
        issue_body = issue.json()
        assert issue_body["handled"] is True
        assert issue_body["action"] == "issue_created"
        assert issue_body["event"]["payload"]["branch"] == ""
        assert issue_body["event"]["payload"]["number"] == 43
