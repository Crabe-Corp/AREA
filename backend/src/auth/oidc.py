from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

from src.auth.config import AuthSettings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


class OidcConfigurationError(Exception):
    """Raised when Google OAuth2 credentials are missing or still placeholders."""


class OidcExchangeError(Exception):
    """Raised when exchanging the authorization code or fetching user info fails."""


@dataclass(frozen=True)
class OidcUserInfo:
    """Normalized identity profile returned by an OIDC provider."""

    provider: str
    provider_user_id: str
    email: str
    email_verified: bool
    name: str


def _require_google_credentials(settings: AuthSettings) -> tuple[str, str]:
    client_id = (settings.google_client_id or "").strip()
    client_secret = (settings.google_client_secret or "").strip()
    if not client_id or not client_secret or client_id.startswith("[PUT_") or client_secret.startswith("[PUT_"):
        raise OidcConfigurationError("Google OAuth2 credentials are not configured.")
    return client_id, client_secret


class GoogleOidcClient:
    """Minimal Google OAuth2 / OIDC client for SSO login (MVP-08)."""

    def build_authorization_url(
        self,
        settings: AuthSettings,
        state: str,
        *,
        code_challenge: str | None = None,
        code_challenge_method: str | None = None,
        redirect_uri: str | None = None,
    ) -> str:
        """Build the Google consent screen redirect URL with optional PKCE parameters."""
        client_id, _ = _require_google_credentials(settings)
        query: dict[str, str] = {
            "client_id": client_id,
            "redirect_uri": redirect_uri or settings.effective_google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
        if code_challenge and code_challenge_method:
            query["code_challenge"] = code_challenge
            query["code_challenge_method"] = code_challenge_method
        params = urlencode(query)
        return f"{GOOGLE_AUTH_URL}?{params}"

    async def exchange_code(
        self,
        code: str,
        settings: AuthSettings,
        *,
        code_verifier: str | None = None,
        redirect_uri: str | None = None,
    ) -> OidcUserInfo:
        """Exchange an authorization code for tokens and fetch the Google user profile."""
        client_id, client_secret = _require_google_credentials(settings)
        token_data: dict[str, str] = {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri or settings.effective_google_redirect_uri,
            "grant_type": "authorization_code",
        }
        if code_verifier:
            token_data["code_verifier"] = code_verifier
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                token_res = await client.post(
                    GOOGLE_TOKEN_URL,
                    data=token_data,
                )
                if token_res.status_code != 200:
                    raise OidcExchangeError("Failed to exchange Google authorization code.")

                access_token = token_res.json().get("access_token")
                if not isinstance(access_token, str) or not access_token:
                    raise OidcExchangeError("Google token response missing access_token.")

                userinfo_res = await client.get(
                    GOOGLE_USERINFO_URL,
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if userinfo_res.status_code != 200:
                    raise OidcExchangeError("Failed to fetch Google user profile.")
                profile = userinfo_res.json()
        except httpx.HTTPError as exc:
            raise OidcExchangeError("Google OAuth2 request failed.") from exc

        sub = profile.get("sub")
        email = profile.get("email")
        if not isinstance(sub, str) or not sub or not isinstance(email, str) or not email:
            raise OidcExchangeError("Google user profile missing required subject or email.")

        raw_name = profile.get("name")
        display_name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else email.split("@")[0]

        return OidcUserInfo(
            provider="google",
            provider_user_id=sub,
            email=email.lower().strip(),
            email_verified=bool(profile.get("email_verified", False)),
            name=display_name[:60],
        )


def get_google_oidc_client() -> GoogleOidcClient:
    """FastAPI dependency returning the Google OIDC client."""
    return GoogleOidcClient()
