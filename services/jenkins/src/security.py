import hmac
import ipaddress
import re
from typing import Annotated
from urllib.parse import urlparse

from fastapi import Depends, Header, HTTPException, status

from src.config import JenkinsServiceSettings, get_settings

JOB_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*$")
BLOCKED_METADATA_HOSTS = frozenset({"169.254.169.254", "metadata.google.internal"})


def verify_internal_token(
    settings: Annotated[JenkinsServiceSettings, Depends(get_settings)],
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


def validate_jenkins_url(raw_url: str) -> str:
    """Validate a user-provided Jenkins server base URL (basic anti-SSRF guard)."""
    cleaned = raw_url.strip().rstrip("/")
    parsed = urlparse(cleaned)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Jenkins base_url must use http or https.")
    if not parsed.hostname:
        raise ValueError("Jenkins base_url must include a valid hostname.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Jenkins base_url must not contain embedded credentials.")
    if parsed.hostname.lower() in BLOCKED_METADATA_HOSTS:
        raise ValueError("Jenkins base_url targets a blocked metadata host.")

    try:
        ip = ipaddress.ip_address(parsed.hostname)
        if ip.is_link_local or ip.is_multicast:
            raise ValueError("Jenkins base_url targets a disallowed IP range.")
    except ValueError as exc:
        if "disallowed IP range" in str(exc):
            raise

    return cleaned


def validate_job_name(value: str) -> str:
    """Validate a Jenkins job name (supports folder paths like folder/job, rejects traversal)."""
    cleaned = value.strip().strip("/")
    if not cleaned or ".." in cleaned.split("/") or not JOB_NAME_RE.match(cleaned):
        raise ValueError("Invalid Jenkins job name.")
    return cleaned
