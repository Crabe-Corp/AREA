import httpx
from fastapi.testclient import TestClient

from src.main import create_app


def _make_app() -> TestClient:
    return TestClient(
        create_app(http_client=httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(200))))
    )


def test_webhook_build_finished_parses_completed_phase() -> None:
    with _make_app() as client:
        res = client.post(
            "/webhooks/parse",
            json={
                "action_name": "build_finished",
                "body": {
                    "name": "area-main",
                    "build": {
                        "number": 12,
                        "phase": "COMPLETED",
                        "status": "FAILURE",
                        "duration": 5400,
                        "full_url": "https://ci.example.com/job/area-main/12/",
                    },
                },
            },
        )
    assert res.status_code == 200
    events = res.json()["events"]
    assert len(events) == 1
    assert events[0]["event_id"] == "area-main#12"
    assert events[0]["payload"]["status"] == "FAILURE"


def test_webhook_build_finished_ignores_started_phase() -> None:
    with _make_app() as client:
        res = client.post(
            "/webhooks/parse",
            json={
                "action_name": "build_finished",
                "body": {"name": "area-main", "build": {"number": 12, "phase": "STARTED"}},
            },
        )
    assert res.status_code == 200
    assert res.json()["events"] == []


def test_webhook_deployment_started_parses_started_phase() -> None:
    with _make_app() as client:
        res = client.post(
            "/webhooks/parse",
            json={
                "action_name": "deployment_started",
                "body": {
                    "name": "deploy-prod",
                    "build": {
                        "number": 5,
                        "phase": "STARTED",
                        "full_url": "https://ci.example.com/job/deploy-prod/5/",
                    },
                },
            },
        )
    assert res.status_code == 200
    events = res.json()["events"]
    assert len(events) == 1
    assert events[0]["payload"]["job"] == "deploy-prod"
    assert events[0]["payload"]["status"] == "STARTED"


def test_webhook_unknown_action_returns_404() -> None:
    with _make_app() as client:
        res = client.post("/webhooks/parse", json={"action_name": "unknown", "body": {}})
    assert res.status_code == 404
