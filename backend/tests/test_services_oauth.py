from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from src.auth.dependencies import get_current_user
from src.db.models.services import OAuthToken, Service
from src.db.session import get_db
from src.main import app
from src.services.credentials import PostgresCredentialProvider
from src.services.oauth_providers import (
    OAuthTokenExchangeResult,
    ServiceOAuthClient,
    ServiceOAuthSettings,
    get_service_oauth_client,
    get_service_oauth_settings,
)

TEST_ENCRYPTION_KEY = "test-master-encryption-key-for-mvp09-sec-crypto"


@dataclass
class FakeUser:
    id: UUID = field(default_factory=uuid4)
    name: str = "Joseph"
    email: str = "joseph@example.com"
    role: str = "user"
    locale: str = "fr"
    is_verified: bool = True
    is_active: bool = True


class _FakeResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def scalar_one_or_none(self) -> Any:
        return self._rows[0] if self._rows else None

    def scalars(self) -> "_FakeResult":
        return self

    def all(self) -> list[Any]:
        return list(self._rows)


class FakeServiceStore:
    """In-memory store backing FakeAsyncSession for Service & OAuthToken queries."""

    def __init__(self) -> None:
        self.services: list[Service] = []
        self.tokens: list[OAuthToken] = []

    def add(self, obj: Any) -> None:
        if isinstance(obj, Service):
            if obj.id is None:
                obj.id = uuid4()
            if obj not in self.services:
                self.services.append(obj)
        elif isinstance(obj, OAuthToken):
            if obj.id is None:
                obj.id = uuid4()
            now = datetime.now(UTC)
            if obj.created_at is None:
                obj.created_at = now
            if obj.updated_at is None:
                obj.updated_at = now
            if obj.service is None:
                obj.service = next((s for s in self.services if s.id == obj.service_id), None)
            if obj not in self.tokens:
                self.tokens.append(obj)


class FakeAsyncSession:
    """Minimal AsyncSession stub evaluating Service and OAuthToken SELECT statements."""

    def __init__(self, store: FakeServiceStore) -> None:
        self._store = store

    def add(self, obj: Any) -> None:
        self._store.add(obj)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        return None

    async def refresh(self, _obj: Any) -> None:
        return None

    async def execute(self, stmt: Any) -> _FakeResult:
        compiled = stmt.compile()
        params = compiled.params
        sql = str(compiled)

        if "FROM oauth_tokens" in sql:
            rows = list(self._store.tokens)
            for key, val in params.items():
                if "user_id" in key:
                    rows = [t for t in rows if t.user_id == val]
                elif "service_id" in key:
                    rows = [t for t in rows if t.service_id == val]
                elif "name" in key:
                    svc = next((s for s in self._store.services if s.name == val), None)
                    rows = [t for t in rows if svc is not None and t.service_id == svc.id]
            if "revoked_at IS NULL" in sql:
                rows = [t for t in rows if t.revoked_at is None]
            rows.sort(key=lambda t: t.updated_at or datetime.min.replace(tzinfo=UTC), reverse=True)
            return _FakeResult(rows)

        if "FROM services" in sql:
            rows = list(self._store.services)
            for key, val in params.items():
                if "name" in key:
                    rows = [s for s in rows if s.name == val]
            if "is_enabled IS true" in sql:
                rows = [s for s in rows if s.is_enabled]
            return _FakeResult(rows)

        return _FakeResult([])


class FakeOAuthClient(ServiceOAuthClient):
    """Stubbed ServiceOAuthClient avoiding real network calls."""

    def __init__(
        self,
        *,
        exchange_result: OAuthTokenExchangeResult | None = None,
        refresh_result: OAuthTokenExchangeResult | None = None,
    ) -> None:
        self.exchange_result = exchange_result or OAuthTokenExchangeResult(
            access_token="gho_plain_access_token_123",
            refresh_token="ghr_plain_refresh_token_456",
            scopes=["repo", "read:user"],
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        self.refresh_result = refresh_result or OAuthTokenExchangeResult(
            access_token="google_refreshed_access_token_999",
            refresh_token="google_rotated_refresh_token_888",
            scopes=["openid", "email"],
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        self.refresh_calls: int = 0

    async def exchange_code(self, **kwargs: Any) -> OAuthTokenExchangeResult:
        return self.exchange_result

    async def refresh_access_token(self, **kwargs: Any) -> OAuthTokenExchangeResult:
        self.refresh_calls += 1
        return self.refresh_result


@pytest.fixture
def oauth_test_env(monkeypatch: pytest.MonkeyPatch) -> Generator[dict[str, Any], None, None]:
    monkeypatch.setenv("JWT_SECRET", "test-only-super-secret-jwt-key-32-chars-minimum")
    store = FakeServiceStore()
    user = FakeUser()
    settings = ServiceOAuthSettings(
        _env_file=None,
        app_base_url="http://localhost:8081",
        token_encryption_key=TEST_ENCRYPTION_KEY,
        GITHUB_CLIENT_ID="gh-client-id",
        GITHUB_CLIENT_SECRET="gh-client-secret",
        GOOGLE_CLIENT_ID="google-client-id",
        GOOGLE_CLIENT_SECRET="google-client-secret",
    )
    oauth_client = FakeOAuthClient()

    async def _override_db() -> AsyncGenerator[FakeAsyncSession, None]:
        yield FakeAsyncSession(store)

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_service_oauth_settings] = lambda: settings
    app.dependency_overrides[get_service_oauth_client] = lambda: oauth_client

    @asynccontextmanager
    async def _session_cm() -> AsyncGenerator[FakeAsyncSession, None]:
        yield FakeAsyncSession(store)

    try:
        yield {
            "client": TestClient(app),
            "store": store,
            "user": user,
            "settings": settings,
            "oauth_client": oauth_client,
            "session_factory": _session_cm,
        }
    finally:
        for dep in (get_current_user, get_db, get_service_oauth_settings, get_service_oauth_client):
            app.dependency_overrides.pop(dep, None)


def test_oauth_config_put_and_get_encrypts_secret(oauth_test_env: dict[str, Any]) -> None:
    client: TestClient = oauth_test_env["client"]
    store: FakeServiceStore = oauth_test_env["store"]
    oauth_test_env["user"].role = "admin"

    put_res = client.put(
        "/api/v1/services/spotify/oauth-config",
        json={
            "display_name": "Spotify",
            "authorize_url": "https://accounts.spotify.com/authorize",
            "token_url": "https://accounts.spotify.com/api/token",
            "scopes": ["user-read-email", "playlist-modify-public"],
            "token_auth_method": "body",
            "supports_refresh": True,
            "client_id": "sp-client-id",
            "client_secret": "sp-super-secret",
        },
    )
    assert put_res.status_code == 200
    body = put_res.json()
    assert body["service"] == "spotify"
    assert body["has_client_secret"] is True
    assert body["configured"] is True
    assert body["source"] == "db"
    assert "sp-super-secret" not in str(body)

    # Stored secret must be encrypted, never plaintext.
    saved_svc = next(s for s in store.services if s.name == "spotify")
    saved_oauth = saved_svc.service_metadata["oauth_config"]
    assert "client_secret" not in saved_oauth
    assert saved_oauth["encrypted_client_secret"] != "sp-super-secret"

    # Updating without client_secret keeps the existing encrypted secret.
    put_res2 = client.put(
        "/api/v1/services/spotify/oauth-config",
        json={
            "authorize_url": "https://accounts.spotify.com/authorize",
            "token_url": "https://accounts.spotify.com/api/token",
            "scopes": ["user-read-email"],
            "token_auth_method": "body",
            "supports_refresh": True,
            "client_id": "sp-client-id",
        },
    )
    assert put_res2.status_code == 200
    assert put_res2.json()["has_client_secret"] is True

    get_res = client.get("/api/v1/services/spotify/oauth-config")
    assert get_res.status_code == 200
    assert get_res.json()["client_id"] == "sp-client-id"
    assert get_res.json()["has_client_secret"] is True


@pytest.mark.asyncio
async def test_full_service_oauth_lifecycle_and_credential_provider(oauth_test_env: dict[str, Any]) -> None:
    client: TestClient = oauth_test_env["client"]
    store: FakeServiceStore = oauth_test_env["store"]
    user: FakeUser = oauth_test_env["user"]
    settings: ServiceOAuthSettings = oauth_test_env["settings"]
    oauth_client: FakeOAuthClient = oauth_test_env["oauth_client"]

    # 1. Initially disconnected
    list_before = client.get("/api/v1/services")
    assert list_before.status_code == 200
    gh_before = next(s for s in list_before.json() if s["service"] == "github")
    assert gh_before["connected"] is False

    # 2. Start OAuth2 authorization
    auth_res = client.get("/api/v1/services/github/authorize")
    assert auth_res.status_code == 200
    auth_body = auth_res.json()
    assert auth_body["authorization_url"].startswith("https://github.com/login/oauth/authorize?")
    state = auth_body["state"]

    # State bound to github must be rejected on google callback
    bad_cb = client.get(f"/api/v1/services/google/callback?code=abc&state={state}")
    assert bad_cb.status_code == 400

    # 3. Complete OAuth2 callback
    cb_res = client.get(f"/api/v1/services/github/callback?code=valid-code&state={state}")
    assert cb_res.status_code == 200

    # Verify token is encrypted at rest and refresh token uses a distinct nonce
    assert len(store.tokens) == 1
    tok_row = store.tokens[0]
    assert tok_row.encrypted_access_token != "gho_plain_access_token_123"
    assert tok_row.encrypted_refresh_token is not None
    assert "ghr_plain_refresh_token_456" not in tok_row.encrypted_refresh_token
    refresh_nonce, _ = tok_row.encrypted_refresh_token.split(":", 1)
    assert refresh_nonce != tok_row.nonce_iv

    # 4. List services now shows connected=True
    list_after = client.get("/api/v1/services")
    gh_after = next(s for s in list_after.json() if s["service"] == "github")
    assert gh_after["connected"] is True
    assert "repo" in gh_after["scopes"]

    # 5. PostgresCredentialProvider decrypts the stored token
    cred_provider = PostgresCredentialProvider(
        session_factory=lambda: oauth_test_env["session_factory"],
        settings=settings,
        oauth_client=oauth_client,
    )
    record = await cred_provider.get_credentials(user.id, "github")
    assert record is not None
    assert record.to_plain_dict()["access_token"] == "gho_plain_access_token_123"
    assert "repo" in record.scopes

    # 6. Disconnect revokes token
    del_res = client.delete("/api/v1/services/github")
    assert del_res.status_code == 200
    assert await cred_provider.get_credentials(user.id, "github") is None


@pytest.mark.asyncio
async def test_credential_provider_auto_refreshes_expired_token(oauth_test_env: dict[str, Any]) -> None:
    client: TestClient = oauth_test_env["client"]
    store: FakeServiceStore = oauth_test_env["store"]
    user: FakeUser = oauth_test_env["user"]
    settings: ServiceOAuthSettings = oauth_test_env["settings"]
    oauth_client: FakeOAuthClient = oauth_test_env["oauth_client"]

    # Seed an already-expired Google token via callback
    oauth_client.exchange_result = OAuthTokenExchangeResult(
        access_token="expired-google-token",
        refresh_token="valid-google-refresh",
        scopes=["openid", "email"],
        expires_at=datetime.now(UTC) - timedelta(minutes=5),
    )
    state = client.get("/api/v1/services/google/authorize").json()["state"]
    assert client.get(f"/api/v1/services/google/callback?code=c&state={state}").status_code == 200

    cred_provider = PostgresCredentialProvider(
        session_factory=lambda: oauth_test_env["session_factory"],
        settings=settings,
        oauth_client=oauth_client,
    )
    record = await cred_provider.get_credentials(user.id, "google")
    assert record is not None
    assert oauth_client.refresh_calls == 1
    assert record.to_plain_dict()["access_token"] == "google_refreshed_access_token_999"
    # Stored ciphertext was updated in DB
    assert store.tokens[0].encrypted_access_token != "expired-google-token"


@pytest.mark.asyncio
async def test_api_key_service_credentials_for_discord(oauth_test_env: dict[str, Any]) -> None:
    client: TestClient = oauth_test_env["client"]
    store: FakeServiceStore = oauth_test_env["store"]
    user: FakeUser = oauth_test_env["user"]
    settings: ServiceOAuthSettings = oauth_test_env["settings"]

    res = client.post(
        "/api/v1/services/discord/credentials",
        json={
            "credentials": {
                "webhook_url": "https://discord.com/api/webhooks/123456/secret-token",
                "bot_token": "discord-bot-secret",
            }
        },
    )
    assert res.status_code == 200
    assert len(store.tokens) == 1
    assert "secret-token" not in store.tokens[0].encrypted_access_token
    assert "discord-bot-secret" not in store.tokens[0].encrypted_access_token

    list_res = client.get("/api/v1/services")
    discord_row = next(s for s in list_res.json() if s["service"] == "discord")
    assert discord_row["connected"] is True

    cred_provider = PostgresCredentialProvider(
        session_factory=lambda: oauth_test_env["session_factory"],
        settings=settings,
    )
    record = await cred_provider.get_credentials(user.id, "discord")
    assert record is not None
    plain = record.to_plain_dict()
    assert plain["webhook_url"] == "https://discord.com/api/webhooks/123456/secret-token"
    assert plain["bot_token"] == "discord-bot-secret"

    assert client.delete("/api/v1/services/discord").status_code == 200
    assert await cred_provider.get_credentials(user.id, "discord") is None


def test_oauth_config_requires_admin_and_blocks_ssrf_urls(oauth_test_env: dict[str, Any]) -> None:
    client: TestClient = oauth_test_env["client"]
    user: FakeUser = oauth_test_env["user"]

    # Non-admin user must be rejected with 403 on both GET and PUT
    user.role = "user"
    assert client.get("/api/v1/services/spotify/oauth-config").status_code == 403
    assert (
        client.put(
            "/api/v1/services/spotify/oauth-config",
            json={
                "authorize_url": "https://accounts.spotify.com/authorize",
                "token_url": "https://accounts.spotify.com/api/token",
            },
        ).status_code
        == 403
    )

    # Admin user must still be blocked from saving non-HTTPS or internal/private SSRF URLs
    user.role = "admin"
    for bad_token_url in (
        "http://accounts.spotify.com/api/token",
        "https://127.0.0.1/token",
        "https://169.254.169.254/latest/meta-data",
        "https://svc_github/token",
        "https://localhost/token",
    ):
        res = client.put(
            "/api/v1/services/spotify/oauth-config",
            json={
                "authorize_url": "https://accounts.spotify.com/authorize",
                "token_url": bad_token_url,
            },
        )
        assert res.status_code == 422, f"Expected 422 for {bad_token_url}, got {res.status_code}"
