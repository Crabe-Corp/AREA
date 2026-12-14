from typing import Any
from urllib.parse import quote

import httpx

from src.schemas import JenkinsCredentials


class JenkinsAPIError(Exception):
    """Structured error raised when an upstream Jenkins API call fails."""

    def __init__(self, status_code: int, detail: str, retry_after: float | None = None) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.retry_after = retry_after


def _job_url_path(job: str) -> str:
    """Convert a Jenkins job name (including folder/job) to its /job/... URL path."""
    segments = [quote(part, safe="") for part in job.split("/") if part]
    return "".join(f"/job/{segment}" for segment in segments)


class JenkinsRestClient:
    """Stateless async HTTP client wrapping the Jenkins REST API."""

    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._http = http_client

    @staticmethod
    def _auth(credentials: JenkinsCredentials) -> tuple[str, str]:
        return (credentials.username, credentials.api_token.get_secret_value())

    @staticmethod
    def _raise_for_status(response: httpx.Response, context: str) -> None:
        if response.status_code < 400:
            return
        retry_after_raw = response.headers.get("Retry-After")
        retry_after = float(retry_after_raw) if retry_after_raw and retry_after_raw.isdigit() else None
        if response.status_code in {401, 403}:
            raise JenkinsAPIError(response.status_code, f"Jenkins authentication failed during {context}.")
        if response.status_code == 404:
            raise JenkinsAPIError(404, f"Jenkins resource not found during {context}.")
        raise JenkinsAPIError(
            502 if response.status_code >= 500 else response.status_code,
            f"Jenkins API error ({response.status_code}) during {context}.",
            retry_after=retry_after,
        )

    async def verify_credentials(self, credentials: JenkinsCredentials) -> dict[str, Any]:
        """Verify Jenkins Basic Auth credentials via GET /me/api/json (fallback /api/json)."""
        url = f"{credentials.base_url}/api/json"
        response = await self._http.get(url, auth=self._auth(credentials))
        self._raise_for_status(response, "credential verification")
        return {
            "jenkins_version": response.headers.get("X-Jenkins"),
            "data": response.json() if response.content else {},
        }

    async def get_last_build(self, credentials: JenkinsCredentials, job: str) -> dict[str, Any] | None:
        """Fetch metadata for the latest build of a Jenkins job."""
        url = f"{credentials.base_url}{_job_url_path(job)}/lastBuild/api/json"
        response = await self._http.get(url, auth=self._auth(credentials))
        if response.status_code == 404:
            return None
        self._raise_for_status(response, f"fetching lastBuild for job '{job}'")
        return response.json()

    async def get_crumb_headers(self, credentials: JenkinsCredentials) -> dict[str, str]:
        """Fetch Jenkins CSRF crumb header when crumbIssuer is enabled."""
        url = f"{credentials.base_url}/crumbIssuer/api/json"
        response = await self._http.get(url, auth=self._auth(credentials))
        if response.status_code == 404:
            return {}
        if response.status_code >= 400:
            self._raise_for_status(response, "fetching CSRF crumb")
        payload = response.json()
        field = payload.get("crumbRequestField")
        crumb = payload.get("crumb")
        if field and crumb:
            return {str(field): str(crumb)}
        return {}

    async def trigger_job(
        self,
        credentials: JenkinsCredentials,
        job: str,
        parameters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Trigger a Jenkins job build (with or without build parameters)."""
        crumb_headers = await self.get_crumb_headers(credentials)
        job_path = _job_url_path(job)
        if parameters:
            url = f"{credentials.base_url}{job_path}/buildWithParameters"
            response = await self._http.post(
                url,
                auth=self._auth(credentials),
                headers=crumb_headers,
                data={k: str(v) for k, v in parameters.items()},
            )
        else:
            url = f"{credentials.base_url}{job_path}/build"
            response = await self._http.post(
                url,
                auth=self._auth(credentials),
                headers=crumb_headers,
            )
        self._raise_for_status(response, f"triggering job '{job}'")
        return {
            "queue_url": response.headers.get("Location"),
            "status_code": response.status_code,
        }

    async def stop_build(
        self,
        credentials: JenkinsCredentials,
        job: str,
        build_number: str | None = None,
    ) -> dict[str, Any]:
        """Abort a running Jenkins build (specific build_number or lastBuild)."""
        crumb_headers = await self.get_crumb_headers(credentials)
        target = build_number or "lastBuild"
        url = f"{credentials.base_url}{_job_url_path(job)}/{target}/stop"
        response = await self._http.post(url, auth=self._auth(credentials), headers=crumb_headers)
        self._raise_for_status(response, f"stopping build '{target}' for job '{job}'")
        return {"build_number": target, "stopped": True, "status_code": response.status_code}

    async def get_build_log(
        self,
        credentials: JenkinsCredentials,
        job: str,
        build_number: str | None = None,
    ) -> dict[str, Any]:
        """Fetch raw consoleText log for a Jenkins build (specific build_number or lastBuild)."""
        target = build_number or "lastBuild"
        url = f"{credentials.base_url}{_job_url_path(job)}/{target}/consoleText"
        response = await self._http.get(url, auth=self._auth(credentials))
        self._raise_for_status(response, f"fetching consoleText for '{job}' build '{target}'")
        return {"build_number": target, "text": response.text}

    async def set_job_enabled(
        self,
        credentials: JenkinsCredentials,
        job: str,
        enabled: bool,
    ) -> dict[str, Any]:
        """Enable or disable a Jenkins job via POST /enable or /disable."""
        crumb_headers = await self.get_crumb_headers(credentials)
        action = "enable" if enabled else "disable"
        url = f"{credentials.base_url}{_job_url_path(job)}/{action}"
        response = await self._http.post(url, auth=self._auth(credentials), headers=crumb_headers)
        self._raise_for_status(response, f"{action} job '{job}'")
        return {"enabled": enabled, "status_code": response.status_code}
