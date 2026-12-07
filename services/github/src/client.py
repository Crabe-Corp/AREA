from typing import Any

import httpx


class GitHubAPIError(Exception):
    """Sanitized error raised when communicating with the GitHub REST API."""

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


class GitHubRestClient:
    """Async client encapsulating GitHub REST API v3 calls."""

    def __init__(self, http_client: httpx.AsyncClient, base_url: str) -> None:
        self._http = http_client
        self._base_url = base_url.rstrip("/")

    def _auth_headers(self, access_token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AREA-GitHub-Connector/0.1.0",
        }

    def _handle_response(self, response: httpx.Response) -> httpx.Response:
        if 200 <= response.status_code < 300:
            return response

        retry_after: float | None = None
        if response.status_code in (403, 429):
            raw_retry = response.headers.get("Retry-After")
            if raw_retry is not None:
                try:
                    retry_after = float(raw_retry)
                except ValueError:
                    retry_after = None

        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            raise GitHubAPIError(
                status_code=429,
                detail="GitHub API rate limit exceeded.",
                retry_after=retry_after,
            )

        error_map = {
            401: (401, "GitHub rejected the user access token (unauthorized)."),
            403: (403, "GitHub token lacks required repository permissions."),
            404: (404, "Target GitHub repository, issue, or pull request was not found."),
            422: (422, "GitHub rejected the request payload as unprocessable."),
            429: (429, "GitHub API rate limit exceeded."),
        }
        mapped_status, detail = error_map.get(
            response.status_code,
            (502, f"GitHub API returned HTTP {response.status_code}."),
        )
        raise GitHubAPIError(status_code=mapped_status, detail=detail, retry_after=retry_after)

    async def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        try:
            response = await self._http.request(method, url, **kwargs)
        except httpx.TimeoutException as exc:
            raise GitHubAPIError(status_code=504, detail="GitHub API request timed out.") from exc
        except httpx.HTTPError as exc:
            raise GitHubAPIError(status_code=502, detail="Failed to reach GitHub API.") from exc
        return self._handle_response(response)

    async def get_authenticated_user(self, access_token: str) -> tuple[dict[str, Any], list[str]]:
        """Fetch authenticated GitHub user identity and token OAuth scopes."""
        url = f"{self._base_url}/user"
        response = await self._request("GET", url, headers=self._auth_headers(access_token))
        raw_scopes = response.headers.get("X-OAuth-Scopes", "")
        scopes = [scope.strip() for scope in raw_scopes.split(",") if scope.strip()]
        return response.json(), scopes

    async def list_pull_requests(
        self,
        access_token: str,
        owner: str,
        repo: str,
        base_branch: str | None = None,
        per_page: int = 30,
    ) -> list[dict[str, Any]]:
        """List open pull requests sorted by update timestamp descending."""
        url = f"{self._base_url}/repos/{owner}/{repo}/pulls"
        params: dict[str, str | int] = {
            "state": "open",
            "sort": "updated",
            "direction": "desc",
            "per_page": per_page,
        }
        if base_branch:
            params["base"] = base_branch
        response = await self._request("GET", url, headers=self._auth_headers(access_token), params=params)
        data = response.json()
        if not isinstance(data, list):
            raise GitHubAPIError(status_code=502, detail="Unexpected payload from GitHub pulls endpoint.")
        return data

    async def list_issues(
        self,
        access_token: str,
        owner: str,
        repo: str,
        label: str | None = None,
        per_page: int = 30,
    ) -> list[dict[str, Any]]:
        """List open repository issues sorted by creation timestamp descending."""
        url = f"{self._base_url}/repos/{owner}/{repo}/issues"
        params: dict[str, str | int] = {
            "state": "open",
            "sort": "created",
            "direction": "desc",
            "per_page": per_page,
        }
        if label:
            params["labels"] = label
        response = await self._request("GET", url, headers=self._auth_headers(access_token), params=params)
        data = response.json()
        if not isinstance(data, list):
            raise GitHubAPIError(status_code=502, detail="Unexpected payload from GitHub issues endpoint.")
        return data

    async def create_issue(
        self,
        access_token: str,
        owner: str,
        repo: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a GitHub issue in owner/repo."""
        url = f"{self._base_url}/repos/{owner}/{repo}/issues"
        response = await self._request("POST", url, headers=self._auth_headers(access_token), json=payload)
        return response.json()

    async def comment_issue(
        self,
        access_token: str,
        owner: str,
        repo: str,
        number: int,
        body: str,
    ) -> dict[str, Any]:
        """Post a comment on a GitHub pull request or issue."""
        url = f"{self._base_url}/repos/{owner}/{repo}/issues/{number}/comments"
        response = await self._request(
            "POST",
            url,
            headers=self._auth_headers(access_token),
            json={"body": body},
        )
        return response.json()
