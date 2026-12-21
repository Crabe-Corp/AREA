from collections.abc import Generator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from src.auth.config import AuthSettings
from src.auth.email import get_email_sender
from src.auth.oidc import GoogleOidcClient, OidcUserInfo, get_google_oidc_client
from src.auth.repository import get_auth_repository
from src.auth.sec_auth import compute_pkce_s256_challenge, reset_in_memory_sec_auth_stores
from src.auth.security import (
    InvalidAccessTokenError,
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from src.main import app

TEST_JWT_SECRET = "test-only-super-secret-jwt-key-32-chars-minimum"


@dataclass
class FakeUser:
    id: UUID
    name: str
    email: str
    password_hash: str | None
    role: str = "user"
    locale: str = "fr"
    is_verified: bool = False
    is_active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class FakeVerificationToken:
    id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    used_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class FakeSession:
    id: UUID
    user_id: UUID
    refresh_token_hash: str
    expires_at: datetime
    user_agent: str | None = None
    ip_address: str | None = None
    revoked_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class InMemoryAuthRepository:
    """In-memory AuthRepository test double (runs in CI without PostgreSQL)."""

    def __init__(self) -> None:
        self.users_by_id: dict[UUID, FakeUser] = {}
        self.users_by_email: dict[str, FakeUser] = {}
        self.verification_tokens: dict[str, FakeVerificationToken] = {}
        self.sessions: dict[str, FakeSession] = {}
        self.oidc_accounts: dict[tuple[str, str], UUID] = {}

    async def get_user_by_id(self, user_id: UUID) -> FakeUser | None:
        return self.users_by_id.get(user_id)

    async def get_user_by_email(self, email: str) -> FakeUser | None:
        return self.users_by_email.get(email)

    async def create_user_with_verification_token(
        self,
        *,
        name: str,
        email: str,
        password_hash: str,
        locale: str,
        token_hash: str,
        token_expires_at: datetime,
    ) -> FakeUser:
        user = FakeUser(
            id=uuid4(),
            name=name,
            email=email,
            password_hash=password_hash,
            locale=locale,
        )
        self.users_by_id[user.id] = user
        self.users_by_email[email] = user
        self.verification_tokens[token_hash] = FakeVerificationToken(
            id=uuid4(),
            user_id=user.id,
            token_hash=token_hash,
            expires_at=token_expires_at,
        )
        return user

    async def get_verification_token(self, token_hash: str) -> FakeVerificationToken | None:
        return self.verification_tokens.get(token_hash)

    async def mark_email_verified(
        self,
        *,
        user: FakeUser,
        token_record: FakeVerificationToken,
        verified_at: datetime,
    ) -> None:
        user.is_verified = True
        token_record.used_at = verified_at

    async def replace_verification_token(
        self,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
        invalidated_at: datetime,
    ) -> FakeVerificationToken:
        for existing in self.verification_tokens.values():
            if existing.user_id == user_id and existing.used_at is None:
                existing.used_at = invalidated_at
        new_token = FakeVerificationToken(
            id=uuid4(),
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.verification_tokens[token_hash] = new_token
        return new_token

    async def create_session(
        self,
        *,
        user_id: UUID,
        refresh_token_hash: str,
        expires_at: datetime,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> FakeSession:
        session = FakeSession(
            id=uuid4(),
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.sessions[refresh_token_hash] = session
        return session

    async def get_session_by_refresh_hash(
        self,
        refresh_token_hash: str,
    ) -> FakeSession | None:
        return self.sessions.get(refresh_token_hash)

    async def rotate_session(
        self,
        *,
        old_session: FakeSession,
        revoked_at: datetime,
        new_refresh_token_hash: str,
        new_expires_at: datetime,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> FakeSession:
        old_session.revoked_at = revoked_at
        return await self.create_session(
            user_id=old_session.user_id,
            refresh_token_hash=new_refresh_token_hash,
            expires_at=new_expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )

    async def revoke_session(
        self,
        *,
        session: FakeSession,
        revoked_at: datetime,
    ) -> None:
        session.revoked_at = revoked_at

    async def update_password_hash(self, *, user: FakeUser, new_password_hash: str) -> None:
        user.password_hash = new_password_hash

    async def find_or_create_oidc_user(
        self,
        *,
        provider: str,
        provider_user_id: str,
        email: str,
        name: str,
        email_verified: bool,
    ) -> FakeUser:
        existing_uid = self.oidc_accounts.get((provider, provider_user_id))
        if existing_uid is not None and existing_uid in self.users_by_id:
            return self.users_by_id[existing_uid]

        user = self.users_by_email.get(email)
        if user is None:
            user = FakeUser(
                id=uuid4(),
                name=name,
                email=email,
                password_hash=None,
                is_verified=email_verified,
                is_active=True,
            )
            self.users_by_id[user.id] = user
            self.users_by_email[email] = user
        elif email_verified:
            user.is_verified = True

        self.oidc_accounts[(provider, provider_user_id)] = user.id
        return user

    async def export_user_gdpr_data(self, *, user: FakeUser) -> dict[str, Any]:
        return {
            "schema": "solar.gdpr-portability.v1",
            "exported_at": datetime.now(UTC),
            "legal_basis": "GDPR Art. 15 (Right of access) & Art. 20 (Right to data portability)",
            "data_inventory": [
                {
                    "category": "Identity & Account Profile",
                    "table": "users",
                    "purpose": "Account authentication and workflow ownership",
                    "legal_basis": "Contract execution (Art. 6.1.b)",
                    "retention": "Until account deletion (DELETE /api/v1/auth/me)",
                    "excluded_secrets": ["password_hash"],
                },
            ],
            "profile": user,
            "oidc_accounts": [
                {"provider": prov, "email": user.email, "created_at": user.created_at.isoformat()}
                for (prov, _sub), uid in self.oidc_accounts.items()
                if uid == user.id
            ],
            "sessions": [
                {
                    "id": str(sess.id),
                    "user_agent": sess.user_agent,
                    "ip_address": sess.ip_address,
                    "created_at": sess.expires_at.isoformat(),
                    "expires_at": sess.expires_at.isoformat(),
                    "revoked_at": sess.revoked_at.isoformat() if sess.revoked_at else None,
                }
                for sess in self.sessions.values()
                if sess.user_id == user.id
            ],
            "service_connections": [],
            "workflows": [],
            "execution_logs": [],
        }

    async def delete_user(self, *, user: FakeUser) -> None:
        self.users_by_id.pop(user.id, None)
        self.users_by_email.pop(user.email, None)
        for token_hash, sess in list(self.sessions.items()):
            if sess.user_id == user.id:
                del self.sessions[token_hash]
        for key, uid in list(self.oidc_accounts.items()):
            if uid == user.id:
                del self.oidc_accounts[key]

    async def rollback(self) -> None:
        return None


class CapturingEmailSender:
    """Test email sender capturing outgoing verification tokens in memory."""

    def __init__(self) -> None:
        self.sent: list[dict[str, str]] = []

    def send_verification_email(
        self,
        *,
        email: str,
        name: str,
        token: str,
        locale: str = "fr",
    ) -> bool:
        self.sent.append({"email": email, "name": name, "token": token, "locale": locale})
        return True


@pytest.fixture
def auth_env(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender], None, None]:
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)
    reset_in_memory_sec_auth_stores()
    repo = InMemoryAuthRepository()
    mailer = CapturingEmailSender()
    app.dependency_overrides[get_auth_repository] = lambda: repo
    app.dependency_overrides[get_email_sender] = lambda: mailer
    try:
        yield TestClient(app), repo, mailer
    finally:
        reset_in_memory_sec_auth_stores()
        app.dependency_overrides.clear()


def test_auth_settings_rejects_placeholder_secret() -> None:
    with pytest.raises(ValueError, match="JWT_SECRET"):
        AuthSettings(jwt_secret="[PUT_JWT_SECRET_HERE]")


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("SuperPassword123!")
    assert hashed != "SuperPassword123!"
    assert verify_password("SuperPassword123!", hashed) is True
    assert verify_password("WrongPassword!", hashed) is False
    assert verify_password("anything", "not-a-valid-hash") is False


def test_opaque_token_and_jwt_roundtrip() -> None:
    raw = generate_opaque_token()
    assert len(raw) >= 32
    assert hash_token(raw) == hash_token(raw)
    assert hash_token(raw) != raw

    settings = AuthSettings(jwt_secret=TEST_JWT_SECRET)
    user_id = uuid4()
    token = create_access_token(user_id, "user", settings=settings)
    payload = decode_access_token(token, settings=settings)
    assert payload.user_id == user_id
    assert payload.role == "user"

    # Tampered signature or wrong secret must fail
    wrong_settings = AuthSettings(jwt_secret="another-secret-key-for-testing-purposes")
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token, settings=wrong_settings)

    # Expired token must fail
    expired_token = jwt.encode(
        {
            "sub": str(user_id),
            "role": "user",
            "type": "access",
            "iat": datetime.now(UTC) - timedelta(minutes=30),
            "exp": datetime.now(UTC) - timedelta(minutes=15),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )
    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(expired_token, settings=settings)


def test_full_local_auth_lifecycle(
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, repo, mailer = auth_env

    # 1. Register
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Joseph",
            "email": "Joseph@Example.com",
            "password": "SuperPassword123!",
            "locale": "fr",
        },
    )
    assert reg_res.status_code == 201
    assert len(mailer.sent) == 1
    verify_token = mailer.sent[0]["token"]
    assert mailer.sent[0]["email"] == "joseph@example.com"

    # Duplicate email rejected (case-insensitive)
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Joseph 2",
            "email": "joseph@example.com",
            "password": "SuperPassword123!",
        },
    )
    assert dup_res.status_code == 409

    # 2. Login before verification rejected
    unverified_login = client.post(
        "/api/v1/auth/login",
        json={"email": "joseph@example.com", "password": "SuperPassword123!"},
    )
    assert unverified_login.status_code == 403

    # 3. Verify email (valid token)
    verify_res = client.post("/api/v1/auth/verify", json={"token": verify_token})
    assert verify_res.status_code == 200

    # Reusing single-use verification token fails
    reuse_verify = client.post("/api/v1/auth/verify", json={"token": verify_token})
    assert reuse_verify.status_code == 400

    # 4. Login with wrong password fails
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "joseph@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # 5. Login with valid credentials succeeds
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "joseph@example.com", "password": "SuperPassword123!"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] == 900
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # 6. Access protected /me endpoint
    me_unauth = client.get("/api/v1/auth/me")
    assert me_unauth.status_code == 401

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_res.status_code == 200
    profile = me_res.json()
    assert profile["email"] == "joseph@example.com"
    assert profile["name"] == "Joseph"
    assert profile["is_verified"] is True

    # 7. Refresh token rotates session
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    rotated = refresh_res.json()
    assert rotated["refresh_token"] != refresh_token

    # Old refresh token is now revoked
    replay_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert replay_res.status_code == 401

    # 8. Logout revokes new refresh token
    logout_res = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": rotated["refresh_token"]},
    )
    assert logout_res.status_code == 200

    post_logout_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated["refresh_token"]},
    )
    assert post_logout_refresh.status_code == 401
    assert len(repo.sessions) == 2


def test_resend_verification_rotates_token_and_stays_generic(
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, _repo, mailer = auth_env

    # Unknown email still returns generic 200 without sending email
    unknown_res = client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "nobody@example.com"},
    )
    assert unknown_res.status_code == 200
    assert len(mailer.sent) == 0

    # Register unverified user
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Joseph",
            "email": "resend@example.com",
            "password": "SuperPassword123!",
        },
    )
    assert reg_res.status_code == 201
    first_token = mailer.sent[0]["token"]

    # Resend verification invalidates the first token and sends a new one
    resend_res = client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "resend@example.com"},
    )
    assert resend_res.status_code == 200
    assert len(mailer.sent) == 2
    second_token = mailer.sent[1]["token"]
    assert second_token != first_token

    # Old token is now rejected, new token succeeds
    old_verify = client.post("/api/v1/auth/verify", json={"token": first_token})
    assert old_verify.status_code == 400

    new_verify = client.post("/api/v1/auth/verify", json={"token": second_token})
    assert new_verify.status_code == 200

    # Resend after account is already verified returns generic 200 and sends no email
    already_verified_res = client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "resend@example.com"},
    )
    assert already_verified_res.status_code == 200
    assert len(mailer.sent) == 2


class FakeGoogleOidcClient(GoogleOidcClient):
    """Test double returning a deterministic Google profile without network calls."""

    def __init__(self, profile: OidcUserInfo) -> None:
        self._profile = profile

    async def exchange_code(
        self,
        code: str,
        settings: AuthSettings,
        *,
        code_verifier: str | None = None,
        redirect_uri: str | None = None,
    ) -> OidcUserInfo:
        assert code == "valid-google-code"
        return self._profile


def test_google_oidc_authorize_and_callback_lifecycle(
    monkeypatch: pytest.MonkeyPatch,
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, repo, _mailer = auth_env

    # Without GOOGLE_CLIENT_ID / SECRET -> 503 Service Unavailable
    unconfigured = client.get("/api/v1/auth/oidc/google/authorize")
    assert unconfigured.status_code == 503

    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost:8081/login")

    fake_profile = OidcUserInfo(
        provider="google",
        provider_user_id="google-sub-12345",
        email="joseph.google@gmail.com",
        email_verified=True,
        name="Joseph Google",
    )
    app.dependency_overrides[get_google_oidc_client] = lambda: FakeGoogleOidcClient(fake_profile)

    # 1. Start Google authorization -> returns Google URL + signed state
    auth_res = client.get("/api/v1/auth/oidc/google/authorize")
    assert auth_res.status_code == 200
    auth_data = auth_res.json()
    assert auth_data["authorization_url"].startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert "test-google-client-id.apps.googleusercontent.com" in auth_data["authorization_url"]
    state = auth_data["state"]

    # 2. Invalid / tampered state rejected
    bad_state_res = client.get("/api/v1/auth/oidc/google?code=valid-google-code&state=tampered")
    assert bad_state_res.status_code == 401

    # 3. Valid callback creates user + OIDC binding and issues JWT + refresh token
    cb_res = client.get(f"/api/v1/auth/oidc/google?code=valid-google-code&state={state}")
    assert cb_res.status_code == 200
    tokens = cb_res.json()
    assert tokens["token_type"] == "bearer"

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "joseph.google@gmail.com"
    assert me_res.json()["is_verified"] is True
    assert ("google", "google-sub-12345") in repo.oidc_accounts

    # 4. Unverified Google email is rejected (using a fresh single-use state)
    unverified_profile = OidcUserInfo(
        provider="google",
        provider_user_id="google-sub-999",
        email="unverified@gmail.com",
        email_verified=False,
        name="Unverified",
    )
    app.dependency_overrides[get_google_oidc_client] = lambda: FakeGoogleOidcClient(unverified_profile)
    fresh_state = client.get("/api/v1/auth/oidc/google/authorize").json()["state"]
    unverified_cb = client.get(f"/api/v1/auth/oidc/google?code=valid-google-code&state={fresh_state}")
    assert unverified_cb.status_code == 403


def test_sec_auth_redirect_uri_allow_list(
    monkeypatch: pytest.MonkeyPatch,
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, _repo, _mailer = auth_env
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-client-secret")

    for allowed in (
        "http://localhost:8081/login",
        "solar://oidc/callback",
        "http://127.0.0.1:43210/callback",
    ):
        res = client.get("/api/v1/auth/oidc/google/authorize", params={"redirect_uri": allowed})
        assert res.status_code == 200

    evil = client.get(
        "/api/v1/auth/oidc/google/authorize",
        params={"redirect_uri": "https://evil.example/steal"},
    )
    assert evil.status_code == 400


def test_sec_auth_pkce_s256_and_anti_replay(
    monkeypatch: pytest.MonkeyPatch,
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, _repo, _mailer = auth_env
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    profile = OidcUserInfo(
        provider="google",
        provider_user_id="google-pkce-1",
        email="pkce@gmail.com",
        email_verified=True,
        name="PKCE User",
    )
    app.dependency_overrides[get_google_oidc_client] = lambda: FakeGoogleOidcClient(profile)

    verifier = "a" * 64
    challenge = compute_pkce_s256_challenge(verifier)

    # Reject plain method
    plain_res = client.get(
        "/api/v1/auth/oidc/google/authorize",
        params={"code_challenge": challenge, "code_challenge_method": "plain"},
    )
    assert plain_res.status_code == 400

    # Valid S256 authorize embeds code_challenge
    auth_res = client.get(
        "/api/v1/auth/oidc/google/authorize",
        params={"code_challenge": challenge, "code_challenge_method": "S256"},
    )
    assert auth_res.status_code == 200
    data = auth_res.json()
    assert f"code_challenge={challenge}" in data["authorization_url"]
    assert "code_challenge_method=S256" in data["authorization_url"]
    state = data["state"]

    # Wrong code_verifier fails (and consumes the single-use state!)
    bad_verifier = client.get(
        "/api/v1/auth/oidc/google",
        params={"code": "valid-google-code", "state": state, "code_verifier": "b" * 64},
    )
    assert bad_verifier.status_code == 401

    # Replaying the consumed state even with valid verifier fails (anti-replay)
    replay_res = client.get(
        "/api/v1/auth/oidc/google",
        params={"code": "valid-google-code", "state": state, "code_verifier": verifier},
    )
    assert replay_res.status_code == 401

    # Fresh authorize + valid code_verifier succeeds once, then replay fails
    state2 = client.get(
        "/api/v1/auth/oidc/google/authorize",
        params={"code_challenge": challenge, "code_challenge_method": "S256"},
    ).json()["state"]
    ok_res = client.get(
        "/api/v1/auth/oidc/google",
        params={"code": "valid-google-code", "state": state2, "code_verifier": verifier},
    )
    assert ok_res.status_code == 200
    assert "access_token" in ok_res.json()

    replay2 = client.get(
        "/api/v1/auth/oidc/google",
        params={"code": "valid-google-code", "state": state2, "code_verifier": verifier},
    )
    assert replay2.status_code == 401


def test_sec_auth_login_rate_limit_429(
    monkeypatch: pytest.MonkeyPatch,
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, _repo, _mailer = auth_env
    monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "3")
    monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SEC", "60")

    for _ in range(3):
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "wrong"},
        )
        assert res.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrong"},
    )
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1


def test_sec_gdpr_export_me_inventory_and_no_secrets(
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, _repo, mailer = auth_env
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Alice GDPR",
            "email": "alice-gdpr@epitech.eu",
            "password": "StrongPassword123!",
            "locale": "fr",
        },
    )
    assert reg.status_code == 201
    verify_token = mailer.sent[-1]["token"]
    assert client.post("/api/v1/auth/verify", json={"token": verify_token}).status_code == 200

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice-gdpr@epitech.eu", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    access_token = login_res.json()["access_token"]

    export_res = client.get(
        "/api/v1/auth/me/export",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert export_res.status_code == 200
    data = export_res.json()
    assert data["schema"] == "solar.gdpr-portability.v1"
    assert len(data["data_inventory"]) >= 1
    assert data["profile"]["email"] == "alice-gdpr@epitech.eu"
    assert "password_hash" not in data["profile"]
    assert len(data["sessions"]) == 1
    assert "refresh_token_hash" not in data["sessions"][0]


def test_sec_gdpr_delete_me_cascades_and_invalidates_tokens(
    auth_env: tuple[TestClient, InMemoryAuthRepository, CapturingEmailSender],
) -> None:
    client, _repo, mailer = auth_env
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Bob Erasure",
            "email": "bob-gdpr@epitech.eu",
            "password": "StrongPassword123!",
            "locale": "en",
        },
    )
    assert reg.status_code == 201
    verify_token = mailer.sent[-1]["token"]
    assert client.post("/api/v1/auth/verify", json={"token": verify_token}).status_code == 200

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "bob-gdpr@epitech.eu", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()

    del_res = client.delete(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert del_res.status_code == 200

    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        ).status_code
        == 401
    )
