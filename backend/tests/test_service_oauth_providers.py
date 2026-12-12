from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest

from src.auth.config import AuthSettings
from src.services.crypto import TokenCipher, TokenCipherError, TokenCipherNotConfiguredError
from src.services.oauth_providers import (
    ServiceOAuthClient,
    ServiceOAuthNotConfiguredError,
    ServiceOAuthSettings,
    ServiceOAuthStateError,
    UnsupportedOAuthServiceError,
    create_service_oauth_state,
    decode_service_oauth_state,
    resolve_oauth_provider,
)


def test_build_authorization_url_for_github_and_google() -> None:
    settings = ServiceOAuthSettings(
        _env_file=None,
        app_base_url="http://localhost:8081",
        GITHUB_CLIENT_ID="gh-client-id",
        GITHUB_CLIENT_SECRET="gh-client-secret",
        GOOGLE_CLIENT_ID="google-client-id",
        GOOGLE_CLIENT_SECRET="google-client-secret",
    )
    client = ServiceOAuthClient()

    gh_url = client.build_authorization_url(service="github", state="state-gh", settings=settings)
    parsed_gh = urlparse(gh_url)
    gh_query = parse_qs(parsed_gh.query)
    assert parsed_gh.scheme == "https"
    assert parsed_gh.netloc == "github.com"
    assert gh_query["client_id"] == ["gh-client-id"]
    assert gh_query["redirect_uri"] == ["http://localhost:8081/services?service=github"]
    assert gh_query["state"] == ["state-gh"]
    assert "repo" in gh_query["scope"][0]

    google_url = client.build_authorization_url(service="google", state="state-google", settings=settings)
    google_query = parse_qs(urlparse(google_url).query)
    assert google_query["access_type"] == ["offline"]
    assert google_query["prompt"] == ["consent"]
    assert google_query["client_id"] == ["google-client-id"]


def test_dynamic_custom_service_via_env_only_without_code_changes() -> None:
    settings = ServiceOAuthSettings(
        _env_file=None,
        app_base_url="http://localhost:8081",
        SPOTIFY_AUTHORIZE_URL="https://accounts.spotify.com/authorize",
        SPOTIFY_TOKEN_URL="https://accounts.spotify.com/api/token",
        SPOTIFY_SCOPES="user-read-email playlist-modify-public",
        SPOTIFY_SUPPORTS_REFRESH="true",
        SPOTIFY_CLIENT_ID="sp-id",
        SPOTIFY_CLIENT_SECRET="sp-secret",
    )
    provider = resolve_oauth_provider("spotify", settings=settings)
    assert provider.source == "env"
    assert provider.supports_refresh is True
    assert provider.scopes == ("user-read-email", "playlist-modify-public")

    url = ServiceOAuthClient().build_authorization_url(service="spotify", state="st-sp", settings=settings)
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    assert parsed.netloc == "accounts.spotify.com"
    assert query["client_id"] == ["sp-id"]
    assert query["redirect_uri"] == ["http://localhost:8081/services?service=spotify"]


def test_token_cipher_roundtrip_and_db_override_secret() -> None:
    cipher = TokenCipher("super-secret-master-key-for-tests")
    enc = cipher.encrypt(aad="service-oauth-secret:linear", plaintext="lin-secret-42")
    assert enc.ciphertext_b64 != "lin-secret-42"
    assert (
        cipher.decrypt(aad="service-oauth-secret:linear", ciphertext_b64=enc.ciphertext_b64, nonce_b64=enc.nonce_b64)
        == "lin-secret-42"
    )

    with pytest.raises(TokenCipherError):
        cipher.decrypt(aad="service-oauth-secret:other", ciphertext_b64=enc.ciphertext_b64, nonce_b64=enc.nonce_b64)

    with pytest.raises(TokenCipherNotConfiguredError):
        TokenCipher("[PUT_TOKEN_ENCRYPTION_KEY_HERE]").encrypt(aad="x", plaintext="y")

    settings = ServiceOAuthSettings(_env_file=None, token_encryption_key="super-secret-master-key-for-tests")
    db_override = {
        "authorize_url": "https://linear.app/oauth/authorize",
        "token_url": "https://api.linear.app/oauth/token",
        "scopes": ["read", "write"],
        "client_id": "lin-client-id",
        "encrypted_client_secret": enc.ciphertext_b64,
        "client_secret_nonce": enc.nonce_b64,
    }
    provider = resolve_oauth_provider("linear", settings=settings, db_override=db_override)
    assert provider.source == "db"
    assert settings.credentials_for("linear", db_override=db_override) == ("lin-client-id", "lin-secret-42")


def test_build_authorization_url_rejects_unconfigured_or_non_oauth_service() -> None:
    settings = ServiceOAuthSettings(
        _env_file=None,
        GITHUB_CLIENT_ID="[PUT_GITHUB_CLIENT_ID_HERE]",
        GITHUB_CLIENT_SECRET="[PUT_GITHUB_CLIENT_SECRET_HERE]",
    )
    client = ServiceOAuthClient()

    with pytest.raises(ServiceOAuthNotConfiguredError):
        client.build_authorization_url(service="github", state="state-1", settings=settings)

    with pytest.raises(UnsupportedOAuthServiceError):
        client.build_authorization_url(service="discord", state="state-2", settings=settings)


def test_service_oauth_state_roundtrip_and_guards() -> None:
    auth_settings = AuthSettings(jwt_secret="test-jwt-secret-key-at-least-32-chars!!")
    user_id = uuid4()

    state = create_service_oauth_state(
        user_id=user_id,
        service="github",
        auth_settings=auth_settings,
    )
    decoded_user_id = decode_service_oauth_state(
        state=state,
        expected_service="github",
        expected_user_id=user_id,
        auth_settings=auth_settings,
    )
    assert decoded_user_id == user_id

    with pytest.raises(ServiceOAuthStateError):
        decode_service_oauth_state(state=state, expected_service="google", auth_settings=auth_settings)

    with pytest.raises(ServiceOAuthStateError):
        decode_service_oauth_state(
            state=state,
            expected_service="github",
            expected_user_id=uuid4(),
            auth_settings=auth_settings,
        )
