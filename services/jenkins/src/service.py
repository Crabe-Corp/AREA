import hashlib
import json
from typing import Any

from src.client import JenkinsRestClient
from src.schemas import (
    BuildActionConfig,
    ExecuteReactionRequest,
    ExecuteReactionResponse,
    GetBuildLogReactionConfig,
    JenkinsCredentials,
    JobToggleReactionConfig,
    ManifestAction,
    ManifestParameter,
    ManifestReaction,
    PollActionRequest,
    PollActionResponse,
    ServiceManifest,
    StopBuildReactionConfig,
    TriggerEvent,
    TriggerJobReactionConfig,
    VerifyCredentialsResponse,
    WebhookParseRequest,
    WebhookParseResponse,
)

BUILD_OUTPUT_KEYS = ["job", "build_number", "status", "duration", "url"]
JOB_NAME_PARAM = ManifestParameter(
    name="job_name",
    description="Jenkins job name (supports folder/job).",
    type="string",
    required=True,
)
BUILD_NUMBER_PARAM = ManifestParameter(
    name="build_number",
    description="Optional build number (defaults to lastBuild).",
    type="string",
    required=False,
)


def build_manifest() -> ServiceManifest:
    """Build the Service Discovery manifest for Jenkins (5 Actions + 5 REActions)."""
    return ServiceManifest(
        name="jenkins",
        display_name="Jenkins",
        auth_type="api_key",
        actions=[
            ManifestAction(
                name="build_finished",
                description="Triggered when a Jenkins job build finishes (SUCCESS, FAILURE, UNSTABLE, ABORTED).",
                trigger_types=["poll", "webhook"],
                parameters=[
                    JOB_NAME_PARAM,
                    ManifestParameter(
                        name="status_filter",
                        description="Optional status filter (ANY, SUCCESS, FAILURE, UNSTABLE, ABORTED).",
                        type="string",
                        required=False,
                    ),
                ],
                output_keys=BUILD_OUTPUT_KEYS,
            ),
            ManifestAction(
                name="build_failed",
                description="Triggered when a Jenkins job build finishes with status FAILURE.",
                trigger_types=["poll", "webhook"],
                parameters=[JOB_NAME_PARAM],
                output_keys=BUILD_OUTPUT_KEYS,
            ),
            ManifestAction(
                name="build_unstable",
                description="Triggered when a Jenkins job build finishes with status UNSTABLE.",
                trigger_types=["poll", "webhook"],
                parameters=[JOB_NAME_PARAM],
                output_keys=BUILD_OUTPUT_KEYS,
            ),
            ManifestAction(
                name="build_started",
                description="Triggered as soon as a Jenkins job build starts.",
                trigger_types=["poll", "webhook"],
                parameters=[JOB_NAME_PARAM],
                output_keys=BUILD_OUTPUT_KEYS,
            ),
            ManifestAction(
                name="deployment_started",
                description="Triggered when a Jenkins deployment job build starts.",
                trigger_types=["poll", "webhook"],
                parameters=[JOB_NAME_PARAM],
                output_keys=BUILD_OUTPUT_KEYS,
            ),
        ],
        reactions=[
            ManifestReaction(
                name="trigger_job",
                description="Trigger a Jenkins job build (with optional build parameters).",
                parameters=[
                    JOB_NAME_PARAM,
                    ManifestParameter(
                        name="parameters",
                        description="Optional key-value build parameters.",
                        type="object",
                        required=False,
                    ),
                ],
                output_keys=["queue_id", "job", "queue_url", "status_code"],
            ),
            ManifestReaction(
                name="stop_build",
                description="Abort a running Jenkins build (specific build number or lastBuild).",
                parameters=[JOB_NAME_PARAM, BUILD_NUMBER_PARAM],
                output_keys=["job", "build_number", "stopped"],
            ),
            ManifestReaction(
                name="get_build_log",
                description="Fetch the tail of the console log for a Jenkins build.",
                parameters=[
                    JOB_NAME_PARAM,
                    BUILD_NUMBER_PARAM,
                    ManifestParameter(
                        name="tail_lines",
                        description="Number of trailing log lines to return (default 30).",
                        type="integer",
                        required=False,
                    ),
                ],
                output_keys=["job", "build_number", "log_tail", "line_count"],
            ),
            ManifestReaction(
                name="disable_job",
                description="Disable a Jenkins job so no further builds can run.",
                parameters=[JOB_NAME_PARAM],
                output_keys=["job", "enabled"],
            ),
            ManifestReaction(
                name="enable_job",
                description="Re-enable a previously disabled Jenkins job.",
                parameters=[JOB_NAME_PARAM],
                output_keys=["job", "enabled"],
            ),
        ],
    )


def _hash_event(payload: dict[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


class JenkinsConnectorService:
    """Business logic for Jenkins Actions, REActions, and webhook normalization."""

    def __init__(self, client: JenkinsRestClient) -> None:
        self._client = client

    async def verify_credentials(self, credentials: JenkinsCredentials) -> VerifyCredentialsResponse:
        """Verify user-supplied Jenkins server credentials."""
        result = await self._client.verify_credentials(credentials)
        return VerifyCredentialsResponse(
            valid=True,
            username=credentials.username,
            jenkins_version=result.get("jenkins_version"),
        )

    async def _poll_completed_build(
        self,
        request: PollActionRequest,
        *,
        forced_status: str | None = None,
    ) -> PollActionResponse:
        cfg = BuildActionConfig.model_validate(request.config)
        build = await self._client.get_last_build(request.credentials, cfg.job)
        if build is None or build.get("building", False):
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        build_number = str(build.get("number", ""))
        build_status = str(build.get("result") or "UNKNOWN").upper()
        if not build_number or build_number == request.cursor:
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        required_status = forced_status or cfg.status_filter
        if required_status != "ANY" and build_status != required_status:
            return PollActionResponse(events=[], next_cursor=build_number, last_event_hash=request.last_event_hash)

        payload = {
            "job": cfg.job,
            "build_number": build.get("number"),
            "status": build_status,
            "duration": build.get("duration", 0),
            "url": build.get("url", ""),
        }
        event_hash = _hash_event(payload)
        if event_hash == request.last_event_hash:
            return PollActionResponse(events=[], next_cursor=build_number, last_event_hash=event_hash)

        event = TriggerEvent(event_id=f"{cfg.job}#{build_number}", event_hash=event_hash, payload=payload)
        return PollActionResponse(events=[event], next_cursor=build_number, last_event_hash=event_hash)

    async def poll_build_finished(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Jenkins job's lastBuild and emit an event when a new finished build appears."""
        return await self._poll_completed_build(request)

    async def poll_build_failed(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Jenkins job's lastBuild and emit an event only when a build finishes in FAILURE."""
        return await self._poll_completed_build(request, forced_status="FAILURE")

    async def poll_build_unstable(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Jenkins job's lastBuild and emit an event only when a build finishes in UNSTABLE."""
        return await self._poll_completed_build(request, forced_status="UNSTABLE")

    async def poll_build_started(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Jenkins job's lastBuild and emit an event when a new build starts."""
        cfg = BuildActionConfig.model_validate(request.config)
        build = await self._client.get_last_build(request.credentials, cfg.job)
        if build is None:
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        build_number = str(build.get("number", ""))
        if not build_number or build_number == request.cursor:
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        build_status = "BUILDING" if build.get("building") else str(build.get("result") or "STARTED").upper()
        payload = {
            "job": cfg.job,
            "build_number": build.get("number"),
            "status": build_status,
            "duration": build.get("duration", 0),
            "url": build.get("url", ""),
        }
        event_hash = _hash_event(payload)
        event = TriggerEvent(event_id=f"{cfg.job}#{build_number}", event_hash=event_hash, payload=payload)
        return PollActionResponse(events=[event], next_cursor=build_number, last_event_hash=event_hash)

    async def poll_deployment_started(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Jenkins deployment job's lastBuild and emit an event when a new build starts."""
        return await self.poll_build_started(request)

    async def execute_trigger_job(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Trigger a Jenkins job build via REST API."""
        cfg = TriggerJobReactionConfig.model_validate(request.config)
        result = await self._client.trigger_job(request.credentials, cfg.job, cfg.parameters or None)
        queue_url = result.get("queue_url") or ""
        queue_id = queue_url.rstrip("/").split("/")[-1] if queue_url else ""
        return ExecuteReactionResponse(
            status="success",
            external_id=queue_url or None,
            output={
                "queue_id": queue_id,
                "job": cfg.job,
                "queue_url": queue_url or None,
                "status_code": result.get("status_code"),
            },
        )

    async def execute_stop_build(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Stop a running Jenkins build via REST API."""
        cfg = StopBuildReactionConfig.model_validate(request.config)
        result = await self._client.stop_build(request.credentials, cfg.job, cfg.build_number)
        return ExecuteReactionResponse(
            status="success",
            external_id=f"{cfg.job}#{result['build_number']}",
            output={
                "job": cfg.job,
                "build_number": result["build_number"],
                "stopped": True,
            },
        )

    async def execute_get_build_log(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Fetch and tail the console log of a Jenkins build."""
        cfg = GetBuildLogReactionConfig.model_validate(request.config)
        result = await self._client.get_build_log(request.credentials, cfg.job, cfg.build_number)
        lines = result["text"].splitlines()
        tailed = lines[-cfg.tail_lines :]
        log_tail = "\n".join(tailed)[-cfg.max_chars :]
        return ExecuteReactionResponse(
            status="success",
            external_id=f"{cfg.job}#{result['build_number']}",
            output={
                "job": cfg.job,
                "build_number": result["build_number"],
                "log_tail": log_tail,
                "line_count": len(tailed),
            },
        )

    async def execute_set_job_enabled(
        self,
        request: ExecuteReactionRequest,
        *,
        enabled: bool,
    ) -> ExecuteReactionResponse:
        """Enable or disable a Jenkins job."""
        cfg = JobToggleReactionConfig.model_validate(request.config)
        await self._client.set_job_enabled(request.credentials, cfg.job, enabled=enabled)
        return ExecuteReactionResponse(
            status="success",
            external_id=cfg.job,
            output={"job": cfg.job, "enabled": enabled},
        )

    async def parse_webhook(self, request: WebhookParseRequest) -> WebhookParseResponse:
        """Normalize a Jenkins Notification plugin webhook payload."""
        build = request.body.get("build") or {}
        job_name = str(request.body.get("name") or "")
        build_number = build.get("number")
        phase = str(build.get("phase") or "").upper()
        status_val = str(build.get("status") or phase or "UNKNOWN").upper()

        completed_actions = {"build_finished", "build_failed", "build_unstable"}
        started_actions = {"build_started", "deployment_started"}

        if request.action_name in completed_actions and phase and phase not in {"COMPLETED", "FINALIZED"}:
            return WebhookParseResponse(events=[])
        if request.action_name == "build_failed" and status_val != "FAILURE":
            return WebhookParseResponse(events=[])
        if request.action_name == "build_unstable" and status_val != "UNSTABLE":
            return WebhookParseResponse(events=[])
        if request.action_name in started_actions and phase and phase != "STARTED":
            return WebhookParseResponse(events=[])

        payload = {
            "job": job_name,
            "build_number": build_number,
            "status": status_val,
            "duration": build.get("duration", 0),
            "url": build.get("full_url") or build.get("url") or "",
        }
        event = TriggerEvent(
            event_id=f"{job_name}#{build_number}",
            event_hash=_hash_event(payload),
            payload=payload,
        )
        return WebhookParseResponse(events=[event])
