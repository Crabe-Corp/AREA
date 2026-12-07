from functools import lru_cache
from typing import Any

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.schemas.about import ActionItem, ReactionItem, ServiceItem

FALLBACK_SERVICE_MANIFESTS: dict[str, ServiceItem] = {
    "discord": ServiceItem(
        name="discord",
        actions=[
            ActionItem(
                name="new_message",
                description=(
                    "Triggered when a new message is posted in a Discord channel "
                    "(optional prefix/keyword)"
                ),
            )
        ],
        reactions=[
            ReactionItem(
                name="send_message",
                description="Send a message or rich embed to a Discord channel",
            )
        ],
    ),
    "github": ServiceItem(
        name="github",
        actions=[
            ActionItem(
                name="pull_request_opened",
                description="Triggered when a Pull Request is opened, reopened, or synchronized",
            ),
            ActionItem(
                name="issue_created",
                description="Triggered when an Issue is created or labeled",
            ),
        ],
        reactions=[
            ReactionItem(
                name="create_issue",
                description="Create a new GitHub Issue in a repository",
            ),
            ReactionItem(
                name="comment_pr_or_issue",
                description="Post a comment on a GitHub Pull Request or Issue",
            ),
        ],
    ),
}


class ConnectorClientError(Exception):
    """Error raised when communicating with an internal connector microservice."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class ConnectorSettings(BaseSettings):
    """Internal microservice routing settings on Epsilon_network."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    svc_discord_url: str = "http://svc_discord:8000"
    svc_github_url: str = "http://svc_github:8000"
    internal_service_secret: str = ""
    connector_timeout_sec: float = 5.0
    discovery_timeout_sec: float = 1.0


class ConnectorClient:
    """Async HTTP client calling connector microservices over Epsilon_network."""

    def __init__(
        self,
        settings: ConnectorSettings | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings or ConnectorSettings()
        self._http_client = http_client
        self._service_urls: dict[str, str] = {
            "discord": self._settings.svc_discord_url.rstrip("/"),
            "github": self._settings.svc_github_url.rstrip("/"),
        }

    def _service_base_url(self, service_name: str) -> str:
        url = self._service_urls.get(service_name)
        if not url:
            raise ConnectorClientError(404, f"No connector microservice registered for '{service_name}'.")
        return url

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._settings.internal_service_secret:
            headers["X-Internal-Token"] = self._settings.internal_service_secret
        return headers

    async def _request(
        self,
        method: str,
        url: str,
        timeout: float,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self._http_client is not None:
            response = await self._http_client.request(
                method, url, headers=self._headers(), json=json_body, timeout=timeout
            )
        else:
            client_timeout = httpx.Timeout(timeout, connect=min(timeout, 0.5))
            async with httpx.AsyncClient(timeout=client_timeout) as client:
                response = await client.request(method, url, headers=self._headers(), json=json_body)

        if 200 <= response.status_code < 300:
            return response.json()

        detail = f"Connector returned HTTP {response.status_code}."
        try:
            payload = response.json()
            if isinstance(payload, dict) and "detail" in payload:
                detail = str(payload["detail"])
        except ValueError:
            pass
        raise ConnectorClientError(response.status_code, detail)

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        """Fetch /manifest from a registered connector microservice (returns None if unreachable)."""
        base_url = self._service_base_url(service_name)
        try:
            return await self._request(
                "GET",
                f"{base_url}/manifest",
                timeout=self._settings.discovery_timeout_sec,
            )
        except (httpx.HTTPError, ConnectorClientError):
            return None

    async def discover_about_services(self) -> list[ServiceItem]:
        """Aggregate Service Discovery metadata from registered connector microservices."""
        services: list[ServiceItem] = []
        for service_name in self._service_urls:
            manifest = await self.fetch_manifest(service_name)
            if manifest is not None:
                services.append(
                    ServiceItem(
                        name=str(manifest.get("name", service_name)),
                        actions=[
                            ActionItem(name=a["name"], description=a["description"])
                            for a in manifest.get("actions", [])
                        ],
                        reactions=[
                            ReactionItem(name=r["name"], description=r["description"])
                            for r in manifest.get("reactions", [])
                        ],
                    )
                )
            elif service_name in FALLBACK_SERVICE_MANIFESTS:
                services.append(FALLBACK_SERVICE_MANIFESTS[service_name])
        return services

    async def verify_credentials(self, service_name: str, credentials: dict[str, Any]) -> dict[str, Any]:
        """Forward user-provided credentials to the connector for live verification."""
        base_url = self._service_base_url(service_name)
        return await self._request(
            "POST",
            f"{base_url}/credentials/verify",
            timeout=self._settings.connector_timeout_sec,
            json_body={"credentials": credentials},
        )

    async def poll_action(
        self,
        service_name: str,
        action_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        cursor: str | None = None,
        last_event_hash: str | None = None,
    ) -> dict[str, Any]:
        """Poll a connector Action with user-configured credentials and hook cursor."""
        base_url = self._service_base_url(service_name)
        return await self._request(
            "POST",
            f"{base_url}/actions/{action_name}/poll",
            timeout=self._settings.connector_timeout_sec,
            json_body={
                "credentials": credentials,
                "config": config,
                "cursor": cursor,
                "last_event_hash": last_event_hash,
            },
        )

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a connector REAction with user-configured credentials and interpolated config."""
        base_url = self._service_base_url(service_name)
        return await self._request(
            "POST",
            f"{base_url}/reactions/{reaction_name}/execute",
            timeout=self._settings.connector_timeout_sec,
            json_body={
                "credentials": credentials,
                "config": config,
            },
        )

    async def parse_github_webhook(
        self,
        raw_body: str,
        signature_256: str | None,
        event_type: str,
        webhook_secret: str,
        delivery_id: str | None = None,
    ) -> dict[str, Any]:
        """Forward a raw GitHub webhook delivery to svc_github for HMAC verification and parsing."""
        base_url = self._service_base_url("github")
        return await self._request(
            "POST",
            f"{base_url}/webhooks/parse",
            timeout=self._settings.connector_timeout_sec,
            json_body={
                "raw_body": raw_body,
                "signature_256": signature_256,
                "event_type": event_type,
                "delivery_id": delivery_id,
                "webhook_secret": webhook_secret,
            },
        )


@lru_cache
def get_connector_client() -> ConnectorClient:
    """Return cached connector client for the core API."""
    return ConnectorClient()
