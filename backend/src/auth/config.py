from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthSettings(BaseSettings):
    """Authentication and JWT settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    email_verify_expire_hours: int = 24

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "no-reply@area.local"
    smtp_use_tls: bool = True
    app_base_url: str = "http://localhost:8081"

    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None
    oidc_state_expire_minutes: int = 10
    oidc_allowed_redirect_uris: str = ""
    oidc_allow_loopback_redirect: bool = True
    auth_rate_limit_enabled: bool = True
    auth_rate_limit_max_attempts: int = 3
    auth_rate_limit_window_sec: int = 60

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        """Fail fast if JWT_SECRET is empty or still set to the example placeholder."""
        cleaned = value.strip()
        if not cleaned or cleaned.startswith("[PUT_") and cleaned.endswith("_HERE]"):
            raise ValueError("JWT_SECRET must be set to a real secret value.")
        return cleaned

    @property
    def access_token_expire_seconds(self) -> int:
        """Return access token lifetime in seconds (for TokenResponse.expires_in)."""
        return self.access_token_expire_minutes * 60

    @property
    def effective_google_redirect_uri(self) -> str:
        """Return configured Google OAuth2 callback URL or default to <APP_BASE_URL>/login."""
        if self.google_redirect_uri:
            return self.google_redirect_uri.strip()
        return f"{self.app_base_url.rstrip('/')}/login"

    @property
    def allowed_redirect_uris(self) -> set[str]:
        """Return the explicit allow-list of OAuth2/OIDC redirect URIs (SEC-AUTH)."""
        uris = {
            f"{self.app_base_url.rstrip('/')}/login",
            self.effective_google_redirect_uri,
            "http://localhost:8081/login",
            "http://127.0.0.1:8081/login",
            "http://localhost:3000/login",
            "http://127.0.0.1:3000/login",
            "solar://oidc/callback",
        }
        for entry in self.oidc_allowed_redirect_uris.split(","):
            cleaned = entry.strip()
            if cleaned:
                uris.add(cleaned)
        return uris


def get_auth_settings() -> AuthSettings:
    """Instantiate authentication settings from environment."""
    return AuthSettings()
