import math
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from functools import lru_cache
from typing import Any

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.engine.registry import ServiceRegistry, get_service_registry
from src.schemas.about import ActionItem, ReactionItem, ServiceItem

FALLBACK_SERVICE_MANIFESTS: dict[str, ServiceItem] = {
    "discord": ServiceItem(
        name="discord",
        actions=[
            ActionItem(
                name="new_message",
                description=("Triggered when a new message is posted in a Discord channel (optional prefix/keyword)"),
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


def _parse_retry_after(header_value: str | None) -> float | None:
    """Parse an HTTP Retry-After header (seconds or HTTP-date) into non-negative seconds."""
    if not header_value:
        return None
    raw = header_value.strip()
    if not raw:
        return None
    try:
        parsed = float(raw)
        return max(0.0, parsed) if math.isfinite(parsed) else None
    except ValueError:
        pass
    try:
        target = parsedate_to_datetime(raw)
        if target.tzinfo is None:
            target = target.replace(tzinfo=UTC)
        return max(0.0, (target - datetime.now(UTC)).total_seconds())
    except (TypeError, ValueError):
        return None


class ConnectorClientError(Exception):
    """Error raised when communicating with an internal connector microservice."""

    def __init__(self, status_code: int, detail: str, retry_after: float | None = None) -> None:
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after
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
    svc_jenkins_url: str = "http://svc_jenkins:8000"
    internal_service_secret: str = ""
    connector_timeout_sec: float = 5.0
    discovery_timeout_sec: float = 1.0


class ConnectorClient:
    """Async HTTP client calling connector microservices over Epsilon_network."""

    def __init__(
        self,
        settings: ConnectorSettings | None = None,
        http_client: httpx.AsyncClient | None = None,
        registry: ServiceRegistry | None = None,
    ) -> None:
        self._settings = settings or ConnectorSettings()
        self._http_client = http_client
        self._owned_client: httpx.AsyncClient | None = None
        self._registry = registry or get_service_registry()
        self._service_urls: dict[str, str] = {
            "discord": self._settings.svc_discord_url.rstrip("/"),
            "github": self._settings.svc_github_url.rstrip("/"),
            "jenkins": self._settings.svc_jenkins_url.rstrip("/"),
        }

    def _get_client(self) -> httpx.AsyncClient:
        if self._http_client is not None:
            return self._http_client
        if self._owned_client is None or self._owned_client.is_closed:
            self._owned_client = httpx.AsyncClient(
                limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
            )
        return self._owned_client

    async def aclose(self) -> None:
        """Close the internally managed pooled HTTP client (never closes an injected client)."""
        if self._owned_client is not None and not self._owned_client.is_closed:
            await self._owned_client.aclose()
        self._owned_client = None

    def _service_base_url(self, service_name: str) -> str:
        url = self._service_urls.get(service_name) or self._registry.list_microservice_urls().get(service_name)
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
        client = self._get_client()
        request_timeout = httpx.Timeout(timeout, connect=min(timeout, 0.5))
        response = await client.request(
            method,
            url,
            headers=self._headers(),
            json=json_body,
            timeout=request_timeout,
        )

        if 200 <= response.status_code < 300:
            return response.json()

        detail = f"Connector returned HTTP {response.status_code}."
        try:
            payload = response.json()
            if isinstance(payload, dict) and "detail" in payload:
                detail = str(payload["detail"])
        except ValueError:
            pass
        retry_after = (
            _parse_retry_after(response.headers.get("Retry-After")) if response.status_code in (429, 503) else None
        )
        raise ConnectorClientError(response.status_code, detail, retry_after=retry_after)

    async def check_health(self, service_name: str) -> bool:
        """Return True if the connector microservice responds 200 OK on /health."""
        base_url = self._service_urls.get(service_name) or self._registry.list_microservice_urls().get(service_name)
        if not base_url:
            return False
        client = self._get_client()
        timeout = self._settings.discovery_timeout_sec
        request_timeout = httpx.Timeout(timeout, connect=min(timeout, 0.5))
        try:
            response = await client.request(
                "GET",
                f"{base_url}/health",
                headers=self._headers(),
                timeout=request_timeout,
            )
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        """Fetch /manifest from a registered connector microservice (returns None if unreachable)."""
        base_url = self._service_urls.get(service_name) or self._registry.list_microservice_urls().get(service_name)
        if not base_url:
            return None
        try:
            return await self._request(
                "GET",
                f"{base_url}/manifest",
                timeout=self._settings.discovery_timeout_sec,
            )
        except (httpx.HTTPError, ConnectorClientError):
            return None

    async def discover_about_services(self) -> list[ServiceItem]:
        """Aggregate Service Discovery metadata from microservices and registered BaseService plugins."""
        services: list[ServiceItem] = []
        seen: set[str] = set()

        all_urls = {**self._service_urls, **self._registry.list_microservice_urls()}
        for service_name in all_urls:
            seen.add(service_name)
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
            elif (plugin := self._registry.get_plugin(service_name)) is not None:
                services.append(plugin.to_about_item())
            elif service_name in FALLBACK_SERVICE_MANIFESTS:
                services.append(FALLBACK_SERVICE_MANIFESTS[service_name])

        for service_name, defn in self._registry.list_definitions().items():
            if service_name in seen:
                continue
            plugin = self._registry.get_plugin(service_name)
            if plugin is not None:
                services.append(plugin.to_about_item())
                seen.add(service_name)
            elif defn.execution_mode == "internal" or (
                defn.execution_mode == "microservice" and service_name in all_urls
            ):
                services.append(
                    ServiceItem(
                        name=defn.name,
                        actions=[ActionItem(name=a.name, description=a.description) for a in defn.actions.values()],
                        reactions=[
                            ReactionItem(name=r.name, description=r.description) for r in defn.reactions.values()
                        ],
                    )
                )
                seen.add(service_name)

        return services

    async def verify_credentials(self, service_name: str, credentials: dict[str, Any]) -> dict[str, Any]:
        """Forward user-provided credentials to the connector or plugin for live verification."""
        plugin = self._registry.get_plugin(service_name)
        if plugin is not None and plugin.execution_mode == "internal":
            return await plugin.verify_credentials(credentials)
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
        """Poll a connector Action or in-process BaseTrigger with credentials and hook cursor."""
        plugin = self._registry.get_plugin(service_name)
        if plugin is not None and plugin.execution_mode == "internal":
            try:
                return await plugin.poll_action(
                    action_name,
                    credentials=credentials,
                    config=config,
                    cursor=cursor,
                    last_event_hash=last_event_hash,
                )
            except KeyError as exc:
                raise ConnectorClientError(404, str(exc)) from exc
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
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        """Execute a connector REAction or in-process BaseReaction with interpolated config."""
        plugin = self._registry.get_plugin(service_name)
        if plugin is not None and plugin.execution_mode == "internal":
            try:
                return await plugin.execute_reaction(
                    reaction_name,
                    credentials=credentials,
                    config=config,
                    timeout_sec=timeout_sec,
                )
            except KeyError as exc:
                raise ConnectorClientError(404, str(exc)) from exc
        base_url = self._service_base_url(service_name)
        effective_timeout = timeout_sec if timeout_sec is not None else self._settings.connector_timeout_sec
        return await self._request(
            "POST",
            f"{base_url}/reactions/{reaction_name}/execute",
            timeout=effective_timeout,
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
