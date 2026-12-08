from collections.abc import Generator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from src.auth.config import AuthSettings
from src.auth.email import get_email_sender
from src.auth.repository import get_auth_repository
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
    repo = InMemoryAuthRepository()
    mailer = CapturingEmailSender()
    app.dependency_overrides[get_auth_repository] = lambda: repo
    app.dependency_overrides[get_email_sender] = lambda: mailer
    try:
        yield TestClient(app), repo, mailer
    finally:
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
