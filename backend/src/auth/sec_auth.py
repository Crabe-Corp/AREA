import base64
import hashlib
import hmac
import math
import re
import time
from urllib.parse import urlparse

from src.auth.config import AuthSettings
from src.hooks.config import get_hook_settings
from src.hooks.redis_client import get_redis_client

_PKCE_VERIFIER_RE = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")
_PKCE_CHALLENGE_RE = re.compile(r"^[A-Za-z0-9\-_]{43,128}$")

_IN_MEMORY_RATE_BUCKETS: dict[str, tuple[int, float]] = {}
_IN_MEMORY_USED_NONCES: dict[str, float] = {}


def reset_in_memory_sec_auth_stores() -> None:
    """Clear in-memory SEC-AUTH fallback stores (used by unit tests)."""
    _IN_MEMORY_RATE_BUCKETS.clear()
    _IN_MEMORY_USED_NONCES.clear()


def compute_pkce_s256_challenge(code_verifier: str) -> str:
    """Compute RFC 7636 S256 code_challenge from a code_verifier."""
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def is_valid_pkce_challenge(code_challenge: str) -> bool:
    """Validate that a PKCE S256 code_challenge has valid base64url syntax."""
    return bool(_PKCE_CHALLENGE_RE.match(code_challenge))


def verify_pkce_s256(code_verifier: str, expected_challenge: str) -> bool:
    """Verify a PKCE code_verifier against an expected S256 code_challenge."""
    if not _PKCE_VERIFIER_RE.match(code_verifier):
        return False
    computed = compute_pkce_s256_challenge(code_verifier)
    return hmac.compare_digest(computed, expected_challenge)


def validate_redirect_uri(redirect_uri: str, settings: AuthSettings) -> str:
    """Validate an OAuth2/OIDC redirect_uri against the configured allow-list."""
    cleaned = redirect_uri.strip()
    if not cleaned or len(cleaned) > 512:
        raise ValueError("Redirect URI is empty or too long.")

    parsed = urlparse(cleaned)
    if parsed.fragment:
        raise ValueError("Redirect URI must not contain a fragment.")

    if cleaned in settings.allowed_redirect_uris:
        return cleaned

    if (
        settings.oidc_allow_loopback_redirect
        and parsed.scheme == "http"
        and parsed.hostname in {"127.0.0.1", "localhost"}
        and parsed.port is not None
        and parsed.path == "/callback"
    ):
        return cleaned

    raise ValueError("Redirect URI is not in the allow-list.")


class AuthRateLimiter:
    """Fixed-window rate limiter backed by Redis with an in-memory fallback (SEC-AUTH)."""

    async def check(self, scope: str, client_key: str, settings: AuthSettings) -> int | None:
        """Record an attempt and return Retry-After seconds if limit is exceeded, else None."""
        if not settings.auth_rate_limit_enabled:
            return None

        max_attempts = max(1, settings.auth_rate_limit_max_attempts)
        window_sec = max(1, settings.auth_rate_limit_window_sec)
        key = f"sec_auth:rl:{scope}:{client_key}"

        redis_client = get_redis_client(get_hook_settings())
        if redis_client is not None:
            try:
                count = await redis_client.incr(key)
                if count == 1:
                    await redis_client.expire(key, window_sec)
                if count > max_attempts:
                    ttl = await redis_client.ttl(key)
                    return max(1, int(ttl)) if ttl and ttl > 0 else window_sec
                return None
            except Exception:
                pass

        now = time.monotonic()
        count, reset_at = _IN_MEMORY_RATE_BUCKETS.get(key, (0, now + window_sec))
        if now >= reset_at:
            count = 0
            reset_at = now + window_sec
        count += 1
        _IN_MEMORY_RATE_BUCKETS[key] = (count, reset_at)
        if count > max_attempts:
            return max(1, math.ceil(reset_at - now))
        return None


class OidcStateReplayStore:
    """Single-use nonce store preventing OIDC state token replay (SEC-AUTH)."""

    async def consume_nonce(self, nonce: str, ttl_seconds: int) -> bool:
        """Return True if nonce is fresh and now marked used, False if already replayed."""
        ttl = max(1, ttl_seconds)
        key = f"sec_auth:oidc_nonce:{nonce}"

        redis_client = get_redis_client(get_hook_settings())
        if redis_client is not None:
            try:
                stored = await redis_client.set(key, "1", ex=ttl, nx=True)
                return bool(stored)
            except Exception:
                pass

        now = time.monotonic()
        expired = [k for k, exp in _IN_MEMORY_USED_NONCES.items() if exp <= now]
        for k in expired:
            _IN_MEMORY_USED_NONCES.pop(k, None)

        if nonce in _IN_MEMORY_USED_NONCES:
            return False
        _IN_MEMORY_USED_NONCES[nonce] = now + ttl
        return True
