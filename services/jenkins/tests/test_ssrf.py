import logging
import socket
from typing import Any

import httpx
import pytest

from src.security import SSRFBlockedError, SSRFProtectedTransport, validate_jenkins_url


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://127.0.0.1:8080",
        "http://localhost:8080",
        "http://10.0.0.12:8080",
        "http://172.18.0.2:8080",
        "http://192.168.1.50:8080",
        "http://169.254.169.254/latest/meta-data",
        "http://metadata.google.internal",
        "http://[::1]:8080",
        "http://[::ffff:127.0.0.1]:8080",
        "http://postgres:5432",
        "http://api:8080",
        "file:///etc/passwd",
    ],
)
def test_jenkins_blocks_ssrf_urls(bad_url: str, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="area.security.ssrf"):
        with pytest.raises(SSRFBlockedError):
            validate_jenkins_url(bad_url)

    assert any("[SEC-SSRF] Blocked outbound request" in rec.message for rec in caplog.records)


@pytest.mark.asyncio
async def test_jenkins_transport_blocks_dns_rebinding() -> None:
    calls = {"count": 0}

    def rebinding_resolver(_host: str, _port: int | None) -> list[tuple[Any, ...]]:
        calls["count"] += 1
        ip = "93.184.216.34" if calls["count"] == 1 else "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))]

    inner = httpx.MockTransport(lambda _req: httpx.Response(200, json={"ok": True}))
    transport = SSRFProtectedTransport(inner, resolver=rebinding_resolver)

    async with httpx.AsyncClient(transport=transport, follow_redirects=False) as client:
        ok = await client.get("https://ci.example.com/api/json")
        assert ok.status_code == 200
        with pytest.raises(SSRFBlockedError):
            await client.get("https://ci.example.com/api/json")
