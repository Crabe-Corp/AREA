import hmac
import ipaddress
import logging
import re
import socket
from collections.abc import Callable
from typing import Annotated, Any
from urllib.parse import urlparse

import httpx
from fastapi import Depends, Header, HTTPException, status

from src.config import JenkinsServiceSettings, get_settings

logger = logging.getLogger("area.security.ssrf")

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
DNSResolver = Callable[[str, int | None], list[tuple[Any, ...]]]

JOB_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*$")
BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "ip6-localhost",
        "ip6-loopback",
        "metadata.google.internal",
        "metadata.goog",
        "instance-data",
        "host.docker.internal",
        "gateway.docker.internal",
    }
)
BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".localdomain", ".home.arpa")
DISALLOWED_IPV4_NETWORKS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
)
DISALLOWED_IPV6_NETWORKS = (
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("ff00::/8"),
)


class SSRFBlockedError(ValueError):
    """Raised when a Jenkins outbound URL violates SEC-SSRF protections."""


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


def _parse_ip_literal(hostname: str) -> IPAddress | None:
    cleaned = hostname.strip("[]")
    try:
        return ipaddress.ip_address(cleaned)
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(cleaned))
    except OSError:
        return None


def is_disallowed_ip(ip: IPAddress) -> bool:
    """Return True if an IP address is private, loopback, link-local, metadata, or reserved."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return is_disallowed_ip(ip.ipv4_mapped)
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
        return True
    if isinstance(ip, ipaddress.IPv4Address):
        return any(ip in net for net in DISALLOWED_IPV4_NETWORKS)
    return any(ip in net for net in DISALLOWED_IPV6_NETWORKS)


def _log_blocked(host: str, reason: str, resolved_ip: str | None = None) -> None:
    logger.warning(
        "[SEC-SSRF] Blocked outbound request context=jenkins host=%s resolved_ip=%s reason=%s",
        host or "<empty>",
        resolved_ip or "none",
        reason,
    )


def validate_jenkins_url(raw_url: str) -> str:
    """Validate a user-provided Jenkins server base URL against SEC-SSRF rules."""
    cleaned = raw_url.strip().rstrip("/")
    if not cleaned or any(ch.isspace() or ord(ch) < 32 for ch in cleaned):
        _log_blocked("", "malformed_url")
        raise SSRFBlockedError("Jenkins base_url is empty or contains invalid characters.")
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in {"http", "https"}:
        _log_blocked(parsed.hostname or "", "invalid_scheme")
        raise SSRFBlockedError("Jenkins base_url must use http or https.")
    if not parsed.hostname:
        _log_blocked("", "missing_hostname")
        raise SSRFBlockedError("Jenkins base_url must include a valid hostname.")
    if parsed.username is not None or parsed.password is not None:
        _log_blocked(parsed.hostname, "embedded_credentials")
        raise SSRFBlockedError("Jenkins base_url must not contain embedded credentials.")

    host = parsed.hostname.lower().rstrip(".")
    if host in BLOCKED_HOSTNAMES or any(host.endswith(suffix) for suffix in BLOCKED_SUFFIXES):
        _log_blocked(host, "blocked_internal_hostname")
        raise SSRFBlockedError("Jenkins base_url targets a blocked internal or metadata host.")

    ip_literal = _parse_ip_literal(host)
    if ip_literal is not None:
        if is_disallowed_ip(ip_literal):
            _log_blocked(host, "disallowed_ip_literal", str(ip_literal))
            raise SSRFBlockedError("Jenkins base_url targets a disallowed private or loopback IP range.")
        return cleaned

    if "." not in host:
        _log_blocked(host, "single_label_internal_host")
        raise SSRFBlockedError("Jenkins base_url targets an internal single-label hostname.")

    return cleaned


def validate_jenkins_url_with_dns(
    raw_url: str,
    *,
    resolver: DNSResolver | None = None,
) -> tuple[str, tuple[str, ...]]:
    """Validate Jenkins URL statically and verify every DNS-resolved IP (anti-DNS-rebinding)."""
    cleaned = validate_jenkins_url(raw_url)
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower().rstrip(".")
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)

    ip_literal = _parse_ip_literal(host)
    if ip_literal is not None:
        return cleaned, (str(ip_literal),)

    resolve_fn = resolver or (lambda h, p: socket.getaddrinfo(h, p or 443, type=socket.SOCK_STREAM))
    try:
        addr_infos = resolve_fn(host, port)
    except OSError as exc:
        _log_blocked(host, "dns_resolution_failed")
        raise SSRFBlockedError(f"Could not resolve Jenkins hostname '{host}'.") from exc

    resolved_ips: list[str] = []
    for info in addr_infos:
        ip_obj = ipaddress.ip_address(str(info[4][0]))
        if is_disallowed_ip(ip_obj):
            _log_blocked(host, "dns_resolved_to_disallowed_ip", str(ip_obj))
            raise SSRFBlockedError(f"Jenkins hostname '{host}' resolved to a disallowed IP ('{ip_obj}').")
        if str(ip_obj) not in resolved_ips:
            resolved_ips.append(str(ip_obj))

    if not resolved_ips:
        _log_blocked(host, "dns_no_records")
        raise SSRFBlockedError(f"Jenkins hostname '{host}' did not resolve to any IP address.")

    return cleaned, tuple(resolved_ips)


class SSRFProtectedTransport(httpx.AsyncBaseTransport):
    """httpx transport validating DNS resolution on every Jenkins request (anti-DNS-rebinding)."""

    def __init__(
        self,
        inner: httpx.AsyncBaseTransport | None = None,
        *,
        resolver: DNSResolver | None = None,
    ) -> None:
        self._inner = inner or httpx.AsyncHTTPTransport()
        self._resolver = resolver

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        validate_jenkins_url_with_dns(str(request.url), resolver=self._resolver)
        return await self._inner.handle_async_request(request)

    async def aclose(self) -> None:
        await self._inner.aclose()


def validate_job_name(value: str) -> str:
    """Validate a Jenkins job name (supports folder paths like folder/job, rejects traversal)."""
    cleaned = value.strip().strip("/")
    if not cleaned or ".." in cleaned.split("/") or not JOB_NAME_RE.match(cleaned):
        raise ValueError("Invalid Jenkins job name.")
    return cleaned
