import logging
import socket
from typing import Any

import httpx
import pytest

from src.ai.errors import AICredentialError
from src.ai.provider import validate_provider_base_url
from src.security.ssrf import (
    SSRFBlockedError,
    SSRFProtectedTransport,
    validate_outbound_url,
    validate_outbound_url_with_dns,
)


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://127.0.0.1:8080/health",
        "http://127.0.0.2/admin",
        "http://0.0.0.0:8080",
        "http://localhost:8080/api",
        "http://sub.localhost/test",
        "http://10.0.0.5/internal",
        "http://172.16.0.10:5432",
        "http://192.168.1.1/router",
        "http://100.64.0.1/cgnat",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://[::1]:8080/",
        "http://[::ffff:127.0.0.1]/",
        "http://2130706433/",
        "http://postgres:5432/",
        "http://redis:6379/",
        "http://svc_github:8000/manifest",
        "http://host.docker.internal:8080",
        "http://api.internal/secret",
        "file:///etc/passwd",
        "gopher://127.0.0.1:6379/_INFO",
        "https://user:pass@api.example.com/v1",
    ],
)
def test_validate_outbound_url_blocks_internal_and_private_targets(
    bad_url: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger="area.security.ssrf"):
        with pytest.raises(SSRFBlockedError):
            validate_outbound_url(bad_url, context="test_ssrf")

    assert any("[SEC-SSRF] Blocked outbound request" in rec.message for rec in caplog.records)


def test_validate_outbound_url_allows_public_https() -> None:
    assert validate_outbound_url("https://api.github.com/user") == "https://api.github.com/user"
    assert validate_outbound_url("https://93.184.216.34/hook") == "https://93.184.216.34/hook"


def test_validate_outbound_url_with_dns_blocks_private_resolution(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fake_resolver(_host: str, _port: int | None) -> list[tuple[Any, ...]]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.42", 443))]

    with caplog.at_level(logging.WARNING, logger="area.security.ssrf"):
        with pytest.raises(SSRFBlockedError) as exc_info:
            validate_outbound_url_with_dns(
                "https://attacker-rebind.example.com/token",
                context="oauth_exchange",
                resolver=fake_resolver,
            )

    assert exc_info.value.reason == "dns_resolved_to_disallowed_ip"
    assert exc_info.value.resolved_ip == "10.0.0.42"
    assert any("10.0.0.42" in rec.message and "[SEC-SSRF]" in rec.message for rec in caplog.records)


@pytest.mark.asyncio
async def test_ssrf_protected_transport_blocks_dns_rebinding_between_requests(
    caplog: pytest.LogCaptureFixture,
) -> None:
    calls = {"count": 0}

    def rebinding_resolver(_host: str, _port: int | None) -> list[tuple[Any, ...]]:
        calls["count"] += 1
        if calls["count"] == 1:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 443))]

    inner = httpx.MockTransport(lambda _req: httpx.Response(200, json={"ok": True}))
    transport = SSRFProtectedTransport(inner, context="rebinding_test", resolver=rebinding_resolver)

    async with httpx.AsyncClient(transport=transport, follow_redirects=False) as client:
        first = await client.get("https://rebind.example.com/v1/data")
        assert first.status_code == 200

        with caplog.at_level(logging.WARNING, logger="area.security.ssrf"):
            with pytest.raises(SSRFBlockedError) as exc_info:
                await client.get("https://rebind.example.com/v1/data")

    assert exc_info.value.resolved_ip == "169.254.169.254"
    assert any("dns_resolved_to_disallowed_ip" in rec.message for rec in caplog.records)


def test_ai_validate_provider_base_url_enforces_sec_ssrf() -> None:
    assert validate_provider_base_url("https://api.groq.com/openai/v1") == "https://api.groq.com/openai/v1"
    for bad in ("http://127.0.0.1:11434/v1", "http://169.254.169.254/latest", "http://redis:6379"):
        with pytest.raises(AICredentialError) as exc_info:
            validate_provider_base_url(bad)
        assert exc_info.value.status_code == 422
