import json
import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from urllib.parse import parse_qsl, urlencode
from uuid import UUID

import httpx
import jwt
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.auth.config import AuthSettings, get_auth_settings
from src.security.ssrf import SSRFBlockedError, SSRFProtectedTransport
from src.services.crypto import TokenCipher

DEFAULT_PROVIDERS_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "oauth_providers.json"


class ServiceOAuthError(Exception):
    """Base error for external service OAuth2 flows (MVP-09)."""


class UnsupportedOAuthServiceError(ServiceOAuthError):
    """Raised when a service has no OAuth2 provider definition."""


class ServiceOAuthNotConfiguredError(ServiceOAuthError):
    """Raised when OAuth2 client credentials are missing or still placeholders."""


class ServiceOAuthStateError(ServiceOAuthError):
    """Raised when an OAuth2 state token is invalid, expired, or mismatched."""


class ServiceOAuthExchangeError(ServiceOAuthError):
    """Raised when exchanging or refreshing an OAuth2 token with the provider fails."""


def _is_placeholder(value: str | None) -> bool:
    cleaned = (value or "").strip()
    return not cleaned or cleaned.startswith("[PUT_")


def _parse_bool(raw: str | None) -> bool | None:
    if raw is None or not raw.strip():
        return None
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_scopes(raw_scope: object, fallback: tuple[str, ...] = ()) -> list[str]:
    if isinstance(raw_scope, (list, tuple)):
        return [str(s).strip() for s in raw_scope if str(s).strip()]
    if isinstance(raw_scope, str) and raw_scope.strip():
        return [s.strip() for s in raw_scope.replace(",", " ").split() if s.strip()]
    return list(fallback)


def _parse_extra_params(raw: object) -> dict[str, str]:
    if isinstance(raw, Mapping):
        return {str(k).strip(): str(v).strip() for k, v in raw.items() if str(k).strip()}
    if isinstance(raw, str) and raw.strip():
        return {k: v for k, v in parse_qsl(raw.strip(), keep_blank_values=False)}
    return {}


def _read_dotenv_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, raw_val = stripped.split("=", 1)
        val = raw_val.strip().strip('"').strip("'")
        values[key.strip()] = val
    return values


class ServiceOAuthSettings(BaseSettings):
    """Dynamic, config-driven OAuth2 settings for external AREA services (MVP-09)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="allow",
    )

    app_base_url: str = "http://localhost:8081"
    oauth_state_expire_minutes: int = 10
    token_encryption_key: str | None = None
    oauth_providers_config_path: str | None = None
    oauth_providers_json: str | None = None

    def get_env_value(self, key: str) -> str | None:
        """Read a dynamic config key from model extras, OS env, or local .env file."""
        extra = self.model_extra or {}
        if key in extra and extra[key] is not None:
            return str(extra[key])
        lower_key = key.lower()
        if lower_key in extra and extra[lower_key] is not None:
            return str(extra[lower_key])
        if key in os.environ:
            return os.environ[key]
        dotenv = _read_dotenv_file(Path(".env"))
        return dotenv.get(key)

    def get_cipher(self) -> TokenCipher:
        """Return an AES-256-GCM TokenCipher backed by TOKEN_ENCRYPTION_KEY."""
        return TokenCipher(self.token_encryption_key)

    def load_file_providers(self) -> dict[str, dict[str, Any]]:
        """Load declarative provider definitions from JSON file and/or OAUTH_PROVIDERS_JSON."""
        providers: dict[str, dict[str, Any]] = {}
        config_path = (
            Path(self.oauth_providers_config_path)
            if self.oauth_providers_config_path
            else DEFAULT_PROVIDERS_CONFIG_PATH
        )
        if config_path.is_file():
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for name, entry in loaded.items():
                    if isinstance(entry, dict):
                        providers[name.strip().lower()] = dict(entry)

        if self.oauth_providers_json and self.oauth_providers_json.strip():
            inline = json.loads(self.oauth_providers_json)
            if isinstance(inline, dict):
                for name, entry in inline.items():
                    if isinstance(entry, dict):
                        key = name.strip().lower()
                        merged = dict(providers.get(key, {}))
                        merged.update(entry)
                        providers[key] = merged
        return providers

    def redirect_uri_for(self, service: str, db_override: Mapping[str, Any] | None = None) -> str:
        """Resolve callback URL: DB override -> <SERVICE>_REDIRECT_URI -> default <APP_BASE_URL>/services."""
        if db_override and isinstance(db_override.get("redirect_uri"), str) and db_override["redirect_uri"].strip():
            return db_override["redirect_uri"].strip()
        prefix = service.strip().upper().replace("-", "_")
        env_override = self.get_env_value(f"{prefix}_REDIRECT_URI") or (
            self.get_env_value("GOOGLE_SERVICE_REDIRECT_URI") if prefix == "GOOGLE" else None
        )
        if env_override and env_override.strip():
            return env_override.strip()
        return f"{self.app_base_url.rstrip('/')}/services?service={service}"

    def credentials_for(
        self,
        service: str,
        db_override: Mapping[str, Any] | None = None,
    ) -> tuple[str, str]:
        """Resolve (client_id, client_secret) from DB override (decrypted) or <SERVICE>_CLIENT_* env vars."""
        prefix = service.strip().upper().replace("-", "_")

        db_id = str(db_override.get("client_id") or "").strip() if db_override else ""
        env_id = (self.get_env_value(f"{prefix}_CLIENT_ID") or "").strip()
        client_id = db_id if not _is_placeholder(db_id) else env_id

        client_secret = ""
        if db_override:
            enc_secret = db_override.get("encrypted_client_secret")
            nonce_iv = db_override.get("client_secret_nonce")
            if isinstance(enc_secret, str) and enc_secret and isinstance(nonce_iv, str) and nonce_iv:
                client_secret = self.get_cipher().decrypt(
                    aad=f"service-oauth-secret:{service}",
                    ciphertext_b64=enc_secret,
                    nonce_b64=nonce_iv,
                )
        if _is_placeholder(client_secret):
            client_secret = (self.get_env_value(f"{prefix}_CLIENT_SECRET") or "").strip()

        if _is_placeholder(client_id) or _is_placeholder(client_secret):
            raise ServiceOAuthNotConfiguredError(f"OAuth2 credentials are not configured for service '{service}'.")
        return client_id, client_secret


def get_service_oauth_settings() -> ServiceOAuthSettings:
    """Instantiate external service OAuth2 settings from environment."""
    return ServiceOAuthSettings()


@dataclass(frozen=True)
class OAuthProviderConfig:
    """Resolved OAuth2 endpoint and parameter specification for one external service."""

    service: str
    authorize_url: str
    token_url: str
    scopes: tuple[str, ...]
    token_auth_method: Literal["body", "basic_json"] = "body"
    extra_authorize_params: tuple[tuple[str, str], ...] = ()
    supports_refresh: bool = False
    source: Literal["db", "env", "file"] = "file"


@dataclass(frozen=True)
class OAuthTokenExchangeResult:
    """Normalized OAuth2 token bundle returned by a provider."""

    access_token: str
    refresh_token: str | None
    scopes: list[str]
    expires_at: datetime | None


def resolve_oauth_provider(
    service: str,
    *,
    settings: ServiceOAuthSettings | None = None,
    db_override: Mapping[str, Any] | None = None,
) -> OAuthProviderConfig:
    """Resolve OAuthProviderConfig by merging JSON file defaults, <SERVICE>_* env vars, and optional DB overrides."""
    cfg = settings or get_service_oauth_settings()
    svc = service.strip().lower()
    prefix = svc.upper().replace("-", "_")

    file_defs = cfg.load_file_providers()
    base = dict(file_defs.get(svc, {}))
    source: Literal["db", "env", "file"] = "file"

    env_authorize = (cfg.get_env_value(f"{prefix}_AUTHORIZE_URL") or "").strip()
    env_token = (cfg.get_env_value(f"{prefix}_TOKEN_URL") or "").strip()
    env_scopes = cfg.get_env_value(f"{prefix}_SCOPES")
    env_auth_method = (cfg.get_env_value(f"{prefix}_TOKEN_AUTH_METHOD") or "").strip()
    env_refresh = _parse_bool(cfg.get_env_value(f"{prefix}_SUPPORTS_REFRESH"))
    env_extra = cfg.get_env_value(f"{prefix}_EXTRA_AUTHORIZE_PARAMS")

    if any(
        x is not None and x != ""
        for x in (env_authorize, env_token, env_scopes, env_auth_method, env_refresh, env_extra)
    ):
        source = "env"
        if env_authorize:
            base["authorize_url"] = env_authorize
        if env_token:
            base["token_url"] = env_token
        if env_scopes is not None and env_scopes.strip():
            base["scopes"] = _parse_scopes(env_scopes)
        if env_auth_method in {"body", "basic_json"}:
            base["token_auth_method"] = env_auth_method
        if env_refresh is not None:
            base["supports_refresh"] = env_refresh
        if env_extra is not None and env_extra.strip():
            base["extra_authorize_params"] = _parse_extra_params(env_extra)

    if db_override:
        source = "db"
        for field in (
            "authorize_url",
            "token_url",
            "token_auth_method",
            "supports_refresh",
            "scopes",
            "extra_authorize_params",
        ):
            val = db_override.get(field)
            if val is not None and val != "":
                base[field] = val

    authorize_url = str(base.get("authorize_url") or "").strip()
    token_url = str(base.get("token_url") or "").strip()
    if not authorize_url or not token_url:
        raise UnsupportedOAuthServiceError(f"Service '{service}' has no OAuth2 provider configuration.")

    raw_method = str(base.get("token_auth_method") or "body").strip()
    method: Literal["body", "basic_json"] = "basic_json" if raw_method == "basic_json" else "body"
    scopes = tuple(_parse_scopes(base.get("scopes")))
    extra_params = tuple(_parse_extra_params(base.get("extra_authorize_params")).items())
    supports_refresh = bool(base.get("supports_refresh", False))

    return OAuthProviderConfig(
        service=svc,
        authorize_url=authorize_url,
        token_url=token_url,
        scopes=scopes,
        token_auth_method=method,
        extra_authorize_params=extra_params,
        supports_refresh=supports_refresh,
        source=source,
    )


def list_configured_oauth_providers(settings: ServiceOAuthSettings | None = None) -> list[str]:
    """List OAuth2 service names known from the declarative config file."""
    cfg = settings or get_service_oauth_settings()
    return sorted(cfg.load_file_providers().keys())


def create_service_oauth_state(
    *,
    user_id: UUID,
    service: str,
    auth_settings: AuthSettings | None = None,
    expire_minutes: int = 10,
) -> str:
    """Create a short-lived signed JWT state binding an OAuth2 flow to (user_id, service)."""
    cfg = auth_settings or get_auth_settings()
    now = datetime.now(UTC)
    payload = {
        "type": "service_oauth_state",
        "sub": str(user_id),
        "service": service,
        "nonce": secrets.token_urlsafe(16),
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
    }
    return jwt.encode(payload, cfg.jwt_secret, algorithm=cfg.jwt_algorithm)


def decode_service_oauth_state(
    *,
    state: str,
    expected_service: str,
    expected_user_id: UUID | None = None,
    auth_settings: AuthSettings | None = None,
) -> UUID:
    """Verify a signed service OAuth2 state token and return its bound user_id."""
    cfg = auth_settings or get_auth_settings()
    try:
        raw = jwt.decode(
            state,
            cfg.jwt_secret,
            algorithms=[cfg.jwt_algorithm],
            options={"require": ["type", "sub", "service", "nonce", "iat", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise ServiceOAuthStateError("Invalid or expired OAuth2 state.") from exc

    if raw.get("type") != "service_oauth_state" or raw.get("service") != expected_service:
        raise ServiceOAuthStateError("OAuth2 state service mismatch.")

    try:
        state_user_id = UUID(str(raw["sub"]))
    except ValueError as exc:
        raise ServiceOAuthStateError("Malformed OAuth2 state subject.") from exc

    if expected_user_id is not None and state_user_id != expected_user_id:
        raise ServiceOAuthStateError("OAuth2 state does not match authenticated user.")

    return state_user_id


class ServiceOAuthClient:
    """HTTP client handling OAuth2 authorize URLs, code exchanges, and token refreshes."""

    def build_authorization_url(
        self,
        *,
        service: str,
        state: str,
        settings: ServiceOAuthSettings | None = None,
        db_override: Mapping[str, Any] | None = None,
    ) -> str:
        """Build the provider's OAuth2 authorization URL."""
        cfg = settings or get_service_oauth_settings()
        provider = resolve_oauth_provider(service, settings=cfg, db_override=db_override)
        client_id, _ = cfg.credentials_for(service, db_override=db_override)

        params: list[tuple[str, str]] = [
            ("client_id", client_id),
            ("redirect_uri", cfg.redirect_uri_for(service, db_override=db_override)),
            ("response_type", "code"),
            ("state", state),
        ]
        if provider.scopes:
            params.append(("scope", " ".join(provider.scopes)))
        params.extend(provider.extra_authorize_params)
        return f"{provider.authorize_url}?{urlencode(params)}"

    async def exchange_code(
        self,
        *,
        service: str,
        code: str,
        settings: ServiceOAuthSettings | None = None,
        db_override: Mapping[str, Any] | None = None,
    ) -> OAuthTokenExchangeResult:
        """Exchange an authorization code for access (and optional refresh) tokens."""
        cfg = settings or get_service_oauth_settings()
        provider = resolve_oauth_provider(service, settings=cfg, db_override=db_override)
        client_id, client_secret = cfg.credentials_for(service, db_override=db_override)
        redirect_uri = cfg.redirect_uri_for(service, db_override=db_override)

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
                follow_redirects=False,
                transport=SSRFProtectedTransport(context=f"oauth_exchange:{service}"),
            ) as client:
                if provider.token_auth_method == "basic_json":
                    response = await client.post(
                        provider.token_url,
                        auth=(client_id, client_secret),
                        headers={"Accept": "application/json"},
                        json={
                            "grant_type": "authorization_code",
                            "code": code,
                            "redirect_uri": redirect_uri,
                        },
                    )
                else:
                    response = await client.post(
                        provider.token_url,
                        headers={"Accept": "application/json"},
                        data={
                            "grant_type": "authorization_code",
                            "code": code,
                            "client_id": client_id,
                            "client_secret": client_secret,
                            "redirect_uri": redirect_uri,
                        },
                    )
        except SSRFBlockedError as exc:
            raise ServiceOAuthExchangeError(f"Blocked unsafe OAuth2 token URL for '{service}': {exc}") from exc
        except httpx.HTTPError as exc:
            raise ServiceOAuthExchangeError(f"OAuth2 token request failed for '{service}'.") from exc

        if response.status_code != 200:
            raise ServiceOAuthExchangeError(f"Provider '{service}' rejected OAuth2 code exchange.")

        return self._parse_token_response(response.json(), provider)

    async def refresh_access_token(
        self,
        *,
        service: str,
        refresh_token: str,
        settings: ServiceOAuthSettings | None = None,
        db_override: Mapping[str, Any] | None = None,
    ) -> OAuthTokenExchangeResult:
        """Refresh an expired OAuth2 access token when supported by the provider."""
        cfg = settings or get_service_oauth_settings()
        provider = resolve_oauth_provider(service, settings=cfg, db_override=db_override)
        if not provider.supports_refresh:
            raise ServiceOAuthExchangeError(f"Provider '{service}' does not support token refresh.")
        client_id, client_secret = cfg.credentials_for(service, db_override=db_override)

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
                follow_redirects=False,
                transport=SSRFProtectedTransport(context=f"oauth_refresh:{service}"),
            ) as client:
                response = await client.post(
                    provider.token_url,
                    headers={"Accept": "application/json"},
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": refresh_token,
                        "client_id": client_id,
                        "client_secret": client_secret,
                    },
                )
        except SSRFBlockedError as exc:
            raise ServiceOAuthExchangeError(f"Blocked unsafe OAuth2 token URL for '{service}': {exc}") from exc
        except httpx.HTTPError as exc:
            raise ServiceOAuthExchangeError(f"OAuth2 token refresh failed for '{service}'.") from exc

        if response.status_code != 200:
            raise ServiceOAuthExchangeError(f"Provider '{service}' rejected OAuth2 token refresh.")

        result = self._parse_token_response(response.json(), provider)
        return OAuthTokenExchangeResult(
            access_token=result.access_token,
            refresh_token=result.refresh_token or refresh_token,
            scopes=result.scopes,
            expires_at=result.expires_at,
        )

    @staticmethod
    def _parse_token_response(payload: object, provider: OAuthProviderConfig) -> OAuthTokenExchangeResult:
        if not isinstance(payload, dict) or payload.get("error"):
            raise ServiceOAuthExchangeError(f"Provider '{provider.service}' returned an OAuth2 error.")

        access_token = payload.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise ServiceOAuthExchangeError(f"Provider '{provider.service}' response missing access_token.")

        raw_refresh = payload.get("refresh_token")
        refresh_token = raw_refresh if isinstance(raw_refresh, str) and raw_refresh else None

        expires_in = payload.get("expires_in")
        expires_at: datetime | None = None
        if isinstance(expires_in, (int, float)) and expires_in > 0:
            expires_at = datetime.now(UTC) + timedelta(seconds=int(expires_in))

        return OAuthTokenExchangeResult(
            access_token=access_token,
            refresh_token=refresh_token,
            scopes=_parse_scopes(payload.get("scope"), provider.scopes),
            expires_at=expires_at,
        )


def get_service_oauth_client() -> ServiceOAuthClient:
    """FastAPI dependency returning the external ServiceOAuthClient."""
    return ServiceOAuthClient()
