from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_openapi_v3_contract_served() -> None:
    """Verify OpenAPI v3 schema is generated and contains all MVP endpoints."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    assert spec["openapi"].startswith("3.")
    paths = spec["paths"]
    expected_paths = [
        "/",
        "/health",
        "/about.json",
        "/api/v1/auth/register",
        "/api/v1/auth/verify",
        "/api/v1/auth/resend-verification",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/me",
        "/api/v1/auth/logout",
        "/api/v1/auth/oidc/{provider}/authorize",
        "/api/v1/auth/oidc/{provider}",
        "/api/v1/services",
        "/api/v1/services/{service}/authorize",
        "/api/v1/services/{service}/callback",
        "/api/v1/services/{service}",
        "/api/v1/workflows",
        "/api/v1/workflows/preflight",
        "/api/v1/workflows/{workflow_id}",
        "/api/v1/workflows/{workflow_id}/toggle",
        "/api/v1/workflows/{workflow_id}/preflight",
        "/api/v1/workflows/{workflow_id}/dry-run",
        "/api/v1/workflows/{workflow_id}/execute",
        "/api/v1/workflows/{workflow_id}/logs",
        "/api/v1/workflows/{workflow_id}/hook",
        "/api/v1/workflows/{workflow_id}/hook/rotate-secret",
        "/api/v1/workflows/{workflow_id}/hook/poll-now",
        "/api/v1/webhooks/github/{hook_id}",
    ]
    for path in expected_paths:
        assert path in paths, f"Missing OpenAPI path: {path}"


def test_about_json_contract() -> None:
    """Verify /about.json matches the AREA Service Discovery schema."""
    response = client.get("/about.json")
    assert response.status_code == 200
    payload = response.json()
    assert "client" in payload and "host" in payload["client"]
    assert "server" in payload
    assert isinstance(payload["server"]["current_time"], int)
    assert payload["server"]["current_time"] > 0
    assert isinstance(payload["server"]["services"], list)


def test_health_endpoint() -> None:
    """Verify /health returns 200 OK with expected shape."""
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in ("ok", "degraded")
    assert "checks" in payload
    for key in (
        "api",
        "database",
        "redis",
        "hooks_scheduler",
        "worker",
        "svc_discord",
        "svc_github",
        "mailpit",
        "client_web",
        "reverse_proxy",
    ):
        assert key in payload["checks"]
