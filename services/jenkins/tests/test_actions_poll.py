import httpx
from fastapi.testclient import TestClient

from src.main import create_app

CREDS = {
    "base_url": "https://ci.example.com",
    "username": "ci-bot",
    "api_token": "jenkins-token-123",
}


def _make_app(handler) -> TestClient:
    return TestClient(create_app(http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))))


def test_poll_build_finished_emits_new_completed_build() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/job/area-main/lastBuild/api/json"
        return httpx.Response(
            200,
            json={
                "number": 42,
                "building": False,
                "result": "FAILURE",
                "duration": 18400,
                "url": "https://ci.example.com/job/area-main/42/",
            },
        )

    with _make_app(handler) as client:
        res = client.post(
            "/actions/build_finished/poll",
            json={"credentials": CREDS, "config": {"job": "area-main"}, "cursor": "41"},
        )
    assert res.status_code == 200
    data = res.json()
    assert data["next_cursor"] == "42"
    assert len(data["events"]) == 1
    assert data["events"][0]["event_id"] == "area-main#42"
    assert data["events"][0]["payload"] == {
        "job": "area-main",
        "build_number": 42,
        "status": "FAILURE",
        "duration": 18400,
        "url": "https://ci.example.com/job/area-main/42/",
    }


def test_poll_build_finished_skips_in_progress_and_duplicate_cursor() -> None:
    def building_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 43, "building": True, "result": None})

    with _make_app(building_handler) as client:
        res = client.post(
            "/actions/build_finished/poll",
            json={"credentials": CREDS, "config": {"job": "area-main"}, "cursor": "42"},
        )
    assert res.status_code == 200
    assert res.json()["events"] == []
    assert res.json()["next_cursor"] == "42"

    def same_build_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 42, "building": False, "result": "SUCCESS"})

    with _make_app(same_build_handler) as client:
        res2 = client.post(
            "/actions/build_finished/poll",
            json={"credentials": CREDS, "config": {"job": "area-main"}, "cursor": "42"},
        )
    assert res2.status_code == 200
    assert res2.json()["events"] == []


def test_poll_build_finished_respects_status_filter() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 50, "building": False, "result": "SUCCESS"})

    with _make_app(handler) as client:
        res = client.post(
            "/actions/build_finished/poll",
            json={
                "credentials": CREDS,
                "config": {"job": "area-main", "status_filter": "FAILURE"},
                "cursor": "49",
            },
        )
    assert res.status_code == 200
    assert res.json()["events"] == []
    assert res.json()["next_cursor"] == "50"


def test_poll_deployment_started_supports_folder_job() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/job/prod/job/deploy-api/lastBuild/api/json"
        return httpx.Response(
            200,
            json={
                "number": 7,
                "building": True,
                "result": None,
                "duration": 0,
                "url": "https://ci.example.com/job/prod/job/deploy-api/7/",
            },
        )

    with _make_app(handler) as client:
        res = client.post(
            "/actions/deployment_started/poll",
            json={"credentials": CREDS, "config": {"job": "prod/deploy-api"}, "cursor": "6"},
        )
    assert res.status_code == 200
    data = res.json()
    assert len(data["events"]) == 1
    assert data["events"][0]["payload"]["status"] == "BUILDING"


def test_poll_build_failed_and_unstable_and_started() -> None:
    def success_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 60, "building": False, "result": "SUCCESS"})

    with _make_app(success_handler) as client:
        res_skip = client.post(
            "/actions/build_failed/poll",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job"}, "cursor": "59"},
        )
    assert res_skip.status_code == 200
    assert res_skip.json()["events"] == []

    def fail_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 61, "building": False, "result": "FAILURE"})

    with _make_app(fail_handler) as client:
        res_fail = client.post(
            "/actions/build_failed/poll",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job"}, "cursor": "60"},
        )
    assert res_fail.status_code == 200
    assert len(res_fail.json()["events"]) == 1
    assert res_fail.json()["events"][0]["payload"]["status"] == "FAILURE"

    def unstable_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 62, "building": False, "result": "UNSTABLE"})

    with _make_app(unstable_handler) as client:
        res_unstable = client.post(
            "/actions/build_unstable/poll",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job"}, "cursor": "61"},
        )
    assert res_unstable.status_code == 200
    assert len(res_unstable.json()["events"]) == 1
    assert res_unstable.json()["events"][0]["payload"]["status"] == "UNSTABLE"

    def started_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"number": 63, "building": True, "result": None})

    with _make_app(started_handler) as client:
        res_started = client.post(
            "/actions/build_started/poll",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job"}, "cursor": "62"},
        )
    assert res_started.status_code == 200
    assert len(res_started.json()["events"]) == 1
    assert res_started.json()["events"][0]["payload"]["status"] == "BUILDING"


def test_poll_unknown_action_returns_404() -> None:
    with _make_app(lambda _req: httpx.Response(200, json={})) as client:
        res = client.post("/actions/unknown_action/poll", json={"credentials": CREDS, "config": {}})
    assert res.status_code == 404
