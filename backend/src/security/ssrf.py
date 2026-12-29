import ipaddress
import logging
import socket
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

import httpx

logger = logging.getLogger("area.security.ssrf")

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
DNSResolver = Callable[[str, int | None], list[tuple[Any, ...]]]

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

BLOCKED_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".localdomain",
    ".home.arpa",
)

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
    """Raised when an outbound URL violates SEC-SSRF protections."""

    def __init__(
        self,
        message: str,
        *,
        host: str = "",
        reason: str = "ssrf_blocked",
        resolved_ip: str | None = None,
    ) -> None:
        super().__init__(message)
        self.host = host
        self.reason = reason
        self.resolved_ip = resolved_ip


def _log_blocked(
    *,
    context: str,
    host: str,
    reason: str,
    resolved_ip: str | None = None,
) -> None:
    logger.warning(
        "[SEC-SSRF] Blocked outbound request context=%s host=%s resolved_ip=%s reason=%s",
        context,
        host or "<empty>",
        resolved_ip or "none",
        reason,
    )


def _parse_ip_literal(hostname: str) -> IPAddress | None:
    cleaned = hostname.strip("[]")
    try:
        return ipaddress.ip_address(cleaned)
    except ValueError:
        pass
    try:
        packed = socket.inet_aton(cleaned)
        return ipaddress.IPv4Address(packed)
    except OSError:
        return None


def is_disallowed_ip(ip: IPAddress) -> bool:
    """Return True if an IPv4/IPv6 address is private, loopback, link-local, metadata, or reserved."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return is_disallowed_ip(ip.ipv4_mapped)

    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
        return True

    if isinstance(ip, ipaddress.IPv4Address):
        return any(ip in net for net in DISALLOWED_IPV4_NETWORKS)
    return any(ip in net for net in DISALLOWED_IPV6_NETWORKS)


def _default_resolver(host: str, port: int | None) -> list[tuple[Any, ...]]:
    return socket.getaddrinfo(host, port or 443, type=socket.SOCK_STREAM)


def validate_outbound_url(
    raw_url: str,
    *,
    context: str = "outbound",
    require_https: bool = False,
) -> str:
    """Validate an outbound user-controlled URL statically against SSRF targets."""
    cleaned = raw_url.strip().rstrip("/")
    if not cleaned or any(ch.isspace() or ord(ch) < 32 for ch in cleaned):
        _log_blocked(context=context, host="", reason="malformed_url")
        raise SSRFBlockedError("Outbound URL is empty or contains invalid characters.", reason="malformed_url")

    parsed = urlparse(cleaned)
    allowed_schemes = {"https"} if require_https else {"http", "https"}
    if parsed.scheme.lower() not in allowed_schemes:
        reason = "https_required" if require_https else "invalid_scheme"
        _log_blocked(context=context, host=parsed.hostname or "", reason=reason)
        raise SSRFBlockedError(
            f"Outbound URL must use {'https' if require_https else 'http or https'}.",
            host=parsed.hostname or "",
            reason=reason,
        )

    if not parsed.hostname:
        _log_blocked(context=context, host="", reason="missing_hostname")
        raise SSRFBlockedError("Outbound URL must include a valid hostname.", reason="missing_hostname")

    if parsed.username is not None or parsed.password is not None:
        _log_blocked(context=context, host=parsed.hostname, reason="embedded_credentials")
        raise SSRFBlockedError(
            "Outbound URL must not contain embedded credentials.",
            host=parsed.hostname,
            reason="embedded_credentials",
        )

    host = parsed.hostname.lower().rstrip(".")
    if host in BLOCKED_HOSTNAMES or any(host.endswith(suffix) for suffix in BLOCKED_SUFFIXES):
        _log_blocked(context=context, host=host, reason="blocked_internal_hostname")
        raise SSRFBlockedError(
            f"Outbound URL targets a blocked internal or metadata host ('{host}').",
            host=host,
            reason="blocked_internal_hostname",
        )

    ip_literal = _parse_ip_literal(host)
    if ip_literal is not None:
        if is_disallowed_ip(ip_literal):
            _log_blocked(
                context=context,
                host=host,
                resolved_ip=str(ip_literal),
                reason="disallowed_ip_literal",
            )
            raise SSRFBlockedError(
                f"Outbound URL targets a private, loopback, or reserved IP address ('{ip_literal}').",
                host=host,
                resolved_ip=str(ip_literal),
                reason="disallowed_ip_literal",
            )
        return cleaned

    if "." not in host:
        _log_blocked(context=context, host=host, reason="single_label_internal_host")
        raise SSRFBlockedError(
            f"Outbound URL targets an internal single-label hostname ('{host}').",
            host=host,
            reason="single_label_internal_host",
        )

    return cleaned


def validate_outbound_url_with_dns(
    raw_url: str,
    *,
    context: str = "outbound",
    require_https: bool = False,
    resolver: DNSResolver | None = None,
) -> tuple[str, tuple[str, ...]]:
    """Validate URL statically AND resolve DNS to block private IPs and DNS rebinding."""
    cleaned = validate_outbound_url(raw_url, context=context, require_https=require_https)
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower().rstrip(".")
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)

    ip_literal = _parse_ip_literal(host)
    if ip_literal is not None:
        return cleaned, (str(ip_literal),)

    resolve_fn = resolver or _default_resolver
    try:
        addr_infos = resolve_fn(host, port)
    except OSError as exc:
        _log_blocked(context=context, host=host, reason="dns_resolution_failed")
        raise SSRFBlockedError(
            f"Could not resolve outbound hostname '{host}'.",
            host=host,
            reason="dns_resolution_failed",
        ) from exc

    resolved_ips: list[str] = []
    for info in addr_infos:
        sockaddr = info[4]
        raw_ip = str(sockaddr[0])
        ip_obj = ipaddress.ip_address(raw_ip)
        if is_disallowed_ip(ip_obj):
            _log_blocked(
                context=context,
                host=host,
                resolved_ip=str(ip_obj),
                reason="dns_resolved_to_disallowed_ip",
            )
            raise SSRFBlockedError(
                f"Hostname '{host}' resolved to a disallowed IP address ('{ip_obj}').",
                host=host,
                resolved_ip=str(ip_obj),
                reason="dns_resolved_to_disallowed_ip",
            )
        if str(ip_obj) not in resolved_ips:
            resolved_ips.append(str(ip_obj))

    if not resolved_ips:
        _log_blocked(context=context, host=host, reason="dns_no_records")
        raise SSRFBlockedError(
            f"Hostname '{host}' did not resolve to any IP address.",
            host=host,
            reason="dns_no_records",
        )

    return cleaned, tuple(resolved_ips)


class SSRFProtectedTransport(httpx.AsyncBaseTransport):
    """httpx AsyncBaseTransport enforcing DNS validation at request time (anti-DNS-rebinding)."""

    def __init__(
        self,
        inner: httpx.AsyncBaseTransport | None = None,
        *,
        context: str = "outbound",
        require_https: bool = False,
        resolver: DNSResolver | None = None,
    ) -> None:
        self._inner = inner or httpx.AsyncHTTPTransport()
        self._context = context
        self._require_https = require_https
        self._resolver = resolver

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        validate_outbound_url_with_dns(
            str(request.url),
            context=self._context,
            require_https=self._require_https,
            resolver=self._resolver,
        )
        return await self._inner.handle_async_request(request)

    async def aclose(self) -> None:
        await self._inner.aclose()
