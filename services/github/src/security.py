import hashlib
import hmac
import re
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from src.config import GitHubServiceSettings, get_settings

GITHUB_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
SIGNATURE_256_RE = re.compile(r"^sha256=[0-9a-f]{64}$")


def verify_internal_token(
    settings: Annotated[GitHubServiceSettings, Depends(get_settings)],
    x_internal_token: Annotated[str | None, Header(alias="X-Internal-Token")] = None,
) -> None:
    """Verify the shared internal service token on Epsilon_network when configured."""
    expected = settings.internal_service_secret
    if not expected:
        return
    if not x_internal_token or not hmac.compare_digest(x_internal_token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing internal service token.",
        )


def validate_github_identifier(value: str, field_name: str) -> str:
    """Validate a GitHub owner or repository slug (blocks path traversal)."""
    cleaned = value.strip()
    if cleaned in (".", "..") or not GITHUB_IDENTIFIER_RE.match(cleaned):
        raise ValueError(f"{field_name} must be a valid GitHub identifier.")
    return cleaned


def verify_github_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    webhook_secret: str,
) -> bool:
    """Verify GitHub X-Hub-Signature-256 HMAC-SHA256 signature in constant time."""
    if not webhook_secret or not signature_header:
        return False
    cleaned_sig = signature_header.strip().lower()
    if not SIGNATURE_256_RE.match(cleaned_sig):
        return False
    expected_digest = hmac.new(webhook_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    expected_header = f"sha256={expected_digest}"
    return hmac.compare_digest(cleaned_sig, expected_header)
