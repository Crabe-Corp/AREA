import hashlib
import json
from typing import Any

from src.client import JenkinsRestClient
from src.schemas import (
    BuildActionConfig,
    ExecuteReactionRequest,
    ExecuteReactionResponse,
    JenkinsCredentials,
    ManifestAction,
    ManifestParameter,
    ManifestReaction,
    PollActionRequest,
    PollActionResponse,
    ServiceManifest,
    TriggerEvent,
    TriggerJobReactionConfig,
    VerifyCredentialsResponse,
    WebhookParseRequest,
    WebhookParseResponse,
)

BUILD_OUTPUT_KEYS = ["job", "build_number", "status", "duration", "url"]


def build_manifest() -> ServiceManifest:
    """Build the Service Discovery manifest for Jenkins (2 Actions + 1 REAction)."""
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
                    ManifestParameter(name="job", description="Jenkins job name (or folder/job).", type="string", required=True),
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
                name="deployment_started",
                description="Triggered when a Jenkins deployment job build starts.",
                trigger_types=["poll", "webhook"],
                parameters=[
                    ManifestParameter(name="job", description="Jenkins deployment job name.", type="string", required=True),
                ],
                output_keys=BUILD_OUTPUT_KEYS,
            ),
        ],
        reactions=[
            ManifestReaction(
                name="trigger_job",
                description="Trigger a Jenkins job build (with optional build parameters).",
                parameters=[
                    ManifestParameter(name="job", description="Jenkins job name to trigger.", type="string", required=True),
                    ManifestParameter(
                        name="parameters",
                        description="Optional key-value build parameters.",
                        type="object",
                        required=False,
                    ),
                ],
                output_keys=["job", "queue_url", "status_code"],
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

    async def poll_build_finished(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a Jenkins job's lastBuild and emit an event when a new finished build appears."""
        cfg = BuildActionConfig.model_validate(request.config)
        build = await self._client.get_last_build(request.credentials, cfg.job)
        if build is None or build.get("building", False):
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        build_number = str(build.get("number", ""))
        build_status = str(build.get("result") or "UNKNOWN").upper()
        if not build_number or build_number == request.cursor:
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        if cfg.status_filter != "ANY" and build_status != cfg.status_filter:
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

    async def poll_deployment_started(self, request: PollActionRequest) -> PollActionResponse:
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

    async def execute_trigger_job(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Trigger a Jenkins job build via REST API."""
        cfg = TriggerJobReactionConfig.model_validate(request.config)
        result = await self._client.trigger_job(request.credentials, cfg.job, cfg.parameters or None)
        return ExecuteReactionResponse(
            status="success",
            external_id=result.get("queue_url"),
            output={
                "job": cfg.job,
                "queue_url": result.get("queue_url"),
                "status_code": result.get("status_code"),
            },
        )

    async def parse_webhook(self, request: WebhookParseRequest) -> WebhookParseResponse:
        """Normalize a Jenkins Notification plugin webhook payload."""
        build = request.body.get("build") or {}
        job_name = str(request.body.get("name") or "")
        build_number = build.get("number")
        phase = str(build.get("phase") or "").upper()
        status_val = str(build.get("status") or phase or "UNKNOWN").upper()

        if request.action_name == "build_finished" and phase and phase not in {"COMPLETED", "FINALIZED"}:
            return WebhookParseResponse(events=[])
        if request.action_name == "deployment_started" and phase and phase != "STARTED":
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
