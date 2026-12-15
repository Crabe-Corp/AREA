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


def test_trigger_job_without_parameters_uses_crumb() -> None:
    seen_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_paths.append(request.url.path)
        if request.url.path == "/crumbIssuer/api/json":
            return httpx.Response(200, json={"crumbRequestField": "Jenkins-Crumb", "crumb": "abc123"})
        assert request.url.path == "/job/area-main/build"
        assert request.headers.get("Jenkins-Crumb") == "abc123"
        return httpx.Response(201, headers={"Location": "https://ci.example.com/queue/item/99/"})

    with _make_app(handler) as client:
        res = client.post(
            "/reactions/trigger_job/execute",
            json={"credentials": CREDS, "config": {"job": "area-main"}},
        )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["external_id"] == "https://ci.example.com/queue/item/99/"
    assert data["output"]["job"] == "area-main"
    assert seen_paths == ["/crumbIssuer/api/json", "/job/area-main/build"]


def test_trigger_job_with_parameters_and_no_crumb_issuer() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/crumbIssuer/api/json":
            return httpx.Response(404)
        assert request.url.path == "/job/prod/job/deploy/buildWithParameters"
        assert b"BRANCH=main" in request.content
        return httpx.Response(201, headers={"Location": "https://ci.example.com/queue/item/105/"})

    with _make_app(handler) as client:
        res = client.post(
            "/reactions/trigger_job/execute",
            json={
                "credentials": CREDS,
                "config": {"job": "prod/deploy", "parameters": {"BRANCH": "main"}},
            },
        )
    assert res.status_code == 200
    assert res.json()["output"]["queue_url"] == "https://ci.example.com/queue/item/105/"


def test_stop_build_and_toggle_job_and_get_build_log() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/crumbIssuer/api/json":
            return httpx.Response(200, json={"crumbRequestField": "Jenkins-Crumb", "crumb": "xyz"})
        if request.url.path == "/job/TEST/job/deploy_job/613/stop":
            return httpx.Response(200)
        if request.url.path == "/job/TEST/job/deploy_job/disable":
            return httpx.Response(200)
        if request.url.path == "/job/TEST/job/deploy_job/enable":
            return httpx.Response(200)
        if request.url.path == "/job/TEST/job/deploy_job/lastBuild/consoleText":
            return httpx.Response(200, text="line1\nline2\nERROR: boom\n")
        return httpx.Response(404)

    with _make_app(handler) as client:
        stop_res = client.post(
            "/reactions/stop_build/execute",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job", "build_number": 613}},
        )
        assert stop_res.status_code == 200
        assert stop_res.json()["output"] == {"job": "TEST/deploy_job", "build_number": "613", "stopped": True}

        dis_res = client.post(
            "/reactions/disable_job/execute",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job"}},
        )
        assert dis_res.status_code == 200
        assert dis_res.json()["output"] == {"job": "TEST/deploy_job", "enabled": False}

        en_res = client.post(
            "/reactions/enable_job/execute",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job"}},
        )
        assert en_res.status_code == 200
        assert en_res.json()["output"] == {"job": "TEST/deploy_job", "enabled": True}

        log_res = client.post(
            "/reactions/get_build_log/execute",
            json={"credentials": CREDS, "config": {"job_name": "TEST/deploy_job", "tail_lines": 2}},
        )
        assert log_res.status_code == 200
        assert log_res.json()["output"]["log_tail"] == "line2\nERROR: boom"
        assert log_res.json()["output"]["line_count"] == 2


def test_trigger_job_rejects_path_traversal_and_unknown_reaction() -> None:
    with _make_app(lambda _req: httpx.Response(201)) as client:
        bad_job = client.post(
            "/reactions/trigger_job/execute",
            json={"credentials": CREDS, "config": {"job": "../secret"}},
        )
        assert bad_job.status_code == 422

        unknown = client.post(
            "/reactions/nonexistent/execute",
            json={"credentials": CREDS, "config": {"job": "area-main"}},
        )
        assert unknown.status_code == 404
