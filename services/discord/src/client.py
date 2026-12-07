from typing import Any

import httpx


class DiscordAPIError(Exception):
    """Sanitized error raised when communicating with the Discord REST API."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        retry_after: float | None = None,
    ) -> None:
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after
        super().__init__(detail)


class DiscordRestClient:
    """Async client encapsulating Discord REST API v10 calls."""

    def __init__(self, http_client: httpx.AsyncClient, base_url: str) -> None:
        self._http = http_client
        self._base_url = base_url.rstrip("/")

    def _bot_headers(self, bot_token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bot {bot_token}",
            "Content-Type": "application/json",
            "User-Agent": "AREA-Discord-Connector/0.1.0",
        }

    def _handle_response(self, response: httpx.Response) -> Any:
        if 200 <= response.status_code < 300:
            if response.status_code == 204 or not response.content:
                return {}
            return response.json()

        retry_after: float | None = None
        if response.status_code == 429:
            raw_retry = response.headers.get("Retry-After")
            if raw_retry is not None:
                try:
                    retry_after = float(raw_retry)
                except ValueError:
                    retry_after = None

        error_map = {
            401: (401, "Discord rejected the user bot token (unauthorized)."),
            403: (403, "Discord bot lacks required permissions on the target channel."),
            404: (404, "Target Discord channel or webhook was not found."),
            429: (429, "Discord API rate limit exceeded."),
        }
        mapped_status, detail = error_map.get(
            response.status_code,
            (502, f"Discord API returned HTTP {response.status_code}."),
        )
        raise DiscordAPIError(status_code=mapped_status, detail=detail, retry_after=retry_after)

    async def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        try:
            response = await self._http.request(method, url, **kwargs)
        except httpx.TimeoutException as exc:
            raise DiscordAPIError(status_code=504, detail="Discord API request timed out.") from exc
        except httpx.HTTPError as exc:
            raise DiscordAPIError(status_code=502, detail="Failed to reach Discord API.") from exc
        return self._handle_response(response)

    async def get_current_bot_user(self, bot_token: str) -> dict[str, Any]:
        """Fetch current bot identity from GET /users/@me."""
        url = f"{self._base_url}/users/@me"
        return await self._request("GET", url, headers=self._bot_headers(bot_token))

    async def fetch_channel_messages(
        self,
        bot_token: str,
        channel_id: str,
        after: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Fetch recent messages from a Discord channel."""
        url = f"{self._base_url}/channels/{channel_id}/messages"
        params: dict[str, str | int] = {"limit": limit}
        if after:
            params["after"] = after
        data = await self._request("GET", url, headers=self._bot_headers(bot_token), params=params)
        if not isinstance(data, list):
            raise DiscordAPIError(status_code=502, detail="Unexpected payload from Discord messages endpoint.")
        return data

    async def send_channel_message(
        self,
        bot_token: str,
        channel_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Post a message or embed to a Discord channel using a user bot token."""
        url = f"{self._base_url}/channels/{channel_id}/messages"
        return await self._request("POST", url, headers=self._bot_headers(bot_token), json=payload)

    async def send_webhook_message(
        self,
        webhook_url: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Post a message or embed to a validated user-provided Discord webhook URL."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "AREA-Discord-Connector/0.1.0",
        }
        return await self._request("POST", webhook_url, headers=headers, params={"wait": "true"}, json=payload)
