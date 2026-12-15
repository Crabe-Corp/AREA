from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class ActionDefinition:
    """Metadata describing a trigger action exposed by a service."""

    name: str
    description: str
    output_keys: frozenset[str]
    required_params: frozenset[str] = frozenset()
    trigger_types: tuple[Literal["poll", "webhook"], ...] = ("poll",)
    sample_payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ReactionDefinition:
    """Metadata describing a reaction node exposed by a service."""

    name: str
    description: str
    output_keys: frozenset[str] = frozenset()
    required_params: frozenset[str] = frozenset()
    sample_output: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ServiceDefinition:
    """Full catalog entry for a service (external microservice or internal engine service)."""

    name: str
    display_name: str
    auth_type: Literal["oauth2", "api_key", "none"]
    execution_mode: Literal["microservice", "internal"] = "microservice"
    required_scopes: frozenset[str] = frozenset()
    actions: dict[str, ActionDefinition] = field(default_factory=dict)
    reactions: dict[str, ReactionDefinition] = field(default_factory=dict)

    @property
    def requires_auth(self) -> bool:
        return self.auth_type != "none"


SERVICE_DEFINITIONS: dict[str, ServiceDefinition] = {
    "github": ServiceDefinition(
        name="github",
        display_name="GitHub",
        auth_type="oauth2",
        execution_mode="microservice",
        required_scopes=frozenset({"repo"}),
        actions={
            "pull_request_opened": ActionDefinition(
                name="pull_request_opened",
                description="Triggered when a Pull Request is opened, reopened, or synchronized",
                output_keys=frozenset({"repo", "number", "title", "author", "branch", "url"}),
                required_params=frozenset({"owner", "repo"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "repo": "Crabe-Corp/AREA",
                    "number": 42,
                    "title": "Sample Pull Request",
                    "author": "octocat",
                    "branch": "main",
                    "url": "https://github.com/Crabe-Corp/AREA/pull/42",
                },
            ),
            "issue_created": ActionDefinition(
                name="issue_created",
                description="Triggered when an Issue is created or labeled",
                output_keys=frozenset({"repo", "number", "title", "author", "branch", "url"}),
                required_params=frozenset({"owner", "repo"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "repo": "Crabe-Corp/AREA",
                    "number": 7,
                    "title": "Sample Issue",
                    "author": "octocat",
                    "branch": "",
                    "url": "https://github.com/Crabe-Corp/AREA/issues/7",
                },
            ),
        },
        reactions={
            "create_issue": ReactionDefinition(
                name="create_issue",
                description="Create a new GitHub Issue in a repository",
                output_keys=frozenset({"issue_number", "issue_url", "title", "state"}),
                required_params=frozenset({"owner", "repo", "title"}),
                sample_output={
                    "issue_number": 99,
                    "issue_url": "https://github.com/Crabe-Corp/AREA/issues/99",
                    "title": "Dry-run issue",
                    "state": "open",
                },
            ),
            "comment_pr_or_issue": ReactionDefinition(
                name="comment_pr_or_issue",
                description="Post a comment on a GitHub Pull Request or Issue",
                output_keys=frozenset({"comment_id", "comment_url"}),
                required_params=frozenset({"owner", "repo", "number", "body"}),
                sample_output={
                    "comment_id": "1001",
                    "comment_url": "https://github.com/Crabe-Corp/AREA/issues/42#issuecomment-1001",
                },
            ),
        },
    ),
    "discord": ServiceDefinition(
        name="discord",
        display_name="Discord",
        auth_type="api_key",
        execution_mode="microservice",
        actions={
            "new_message": ActionDefinition(
                name="new_message",
                description="Triggered when a new message is posted in a Discord channel",
                output_keys=frozenset({"message_id", "content", "author", "channel_id", "created_at"}),
                required_params=frozenset({"channel_id"}),
                trigger_types=("poll",),
                sample_payload={
                    "message_id": "123456789012345678",
                    "content": "!deploy prod",
                    "author": "lucas",
                    "channel_id": "987654321098765432",
                    "created_at": "2026-12-07T12:00:00+00:00",
                },
            ),
        },
        reactions={
            "send_message": ReactionDefinition(
                name="send_message",
                description="Send a message or rich embed to a Discord channel",
                output_keys=frozenset({"message_id", "channel_id", "timestamp"}),
                required_params=frozenset(),
                sample_output={
                    "message_id": "223456789012345678",
                    "channel_id": "987654321098765432",
                    "timestamp": "2026-12-07T12:00:01+00:00",
                },
            ),
        },
    ),
    "schedule": ServiceDefinition(
        name="schedule",
        display_name="Schedule",
        auth_type="none",
        execution_mode="internal",
        actions={
            "cron": ActionDefinition(
                name="cron",
                description="Triggered on a recurring 5-field cron schedule (no token required)",
                output_keys=frozenset({"triggered_at", "cron", "timezone", "run_id"}),
                required_params=frozenset({"cron"}),
                trigger_types=("poll",),
                sample_payload={
                    "triggered_at": "2026-12-07T08:00:00+00:00",
                    "cron": "0 8 * * 1-5",
                    "timezone": "Europe/Paris",
                    "run_id": "dry-run-schedule-1",
                },
            ),
            "interval": ActionDefinition(
                name="interval",
                description="Triggered every N seconds (no token required)",
                output_keys=frozenset({"triggered_at", "interval_sec", "run_id"}),
                required_params=frozenset({"interval_sec"}),
                trigger_types=("poll",),
                sample_payload={
                    "triggered_at": "2026-12-07T08:00:00+00:00",
                    "interval_sec": 300,
                    "run_id": "dry-run-interval-1",
                },
            ),
        },
        reactions={},
    ),
    "manual": ServiceDefinition(
        name="manual",
        display_name="Manual Trigger",
        auth_type="none",
        execution_mode="internal",
        actions={
            "manual_trigger": ActionDefinition(
                name="manual_trigger",
                description="Triggered manually when clicking Execute in AREA (no token required)",
                output_keys=frozenset({"triggered_at", "triggered_by", "payload"}),
                required_params=frozenset(),
                trigger_types=("webhook",),
                sample_payload={
                    "triggered_at": "2026-12-15T09:00:00+00:00",
                    "triggered_by": "manual",
                    "payload": {"source": "studio"},
                },
            ),
        },
        reactions={},
    ),
    "webhook": ServiceDefinition(
        name="webhook",
        display_name="Webhook",
        auth_type="none",
        execution_mode="internal",
        actions={
            "incoming_http": ActionDefinition(
                name="incoming_http",
                description="Triggered on receiving an HTTP POST request at the workflow webhook URL",
                output_keys=frozenset({"method", "body", "headers", "received_at"}),
                required_params=frozenset(),
                trigger_types=("webhook",),
                sample_payload={
                    "method": "POST",
                    "body": {"event": "ping", "source": "external"},
                    "headers": {"content-type": "application/json"},
                    "received_at": "2026-12-15T09:00:00+00:00",
                },
            ),
        },
        reactions={},
    ),
    "subworkflow": ServiceDefinition(
        name="subworkflow",
        display_name="Sub-Workflow",
        auth_type="none",
        execution_mode="internal",
        actions={
            "called_by_workflow": ActionDefinition(
                name="called_by_workflow",
                description="Triggered when invoked by another workflow's Execute Workflow node",
                output_keys=frozenset({"caller_workflow_id", "payload", "depth", "triggered_at"}),
                required_params=frozenset(),
                trigger_types=("webhook",),
                sample_payload={
                    "caller_workflow_id": "00000000-0000-0000-0000-000000000001",
                    "payload": {"message": "hello from parent"},
                    "depth": 1,
                    "triggered_at": "2026-12-15T09:00:00+00:00",
                },
            ),
        },
        reactions={
            "execute_workflow": ReactionDefinition(
                name="execute_workflow",
                description="Invoke another workflow owned by your account (max recursion depth 5)",
                output_keys=frozenset({"target_workflow_id", "status", "depth"}),
                required_params=frozenset({"workflow_id"}),
                sample_output={
                    "target_workflow_id": "00000000-0000-0000-0000-000000000002",
                    "status": "queued",
                    "depth": 1,
                },
            ),
        },
    ),
    "google": ServiceDefinition(
        name="google",
        display_name="Google Workspace",
        auth_type="oauth2",
        execution_mode="microservice",
        actions={
            "new_email": ActionDefinition(
                name="new_email",
                description="Triggered when a new email is received in Gmail",
                output_keys=frozenset({"message_id", "from", "subject", "snippet", "received_at"}),
                trigger_types=("poll",),
                sample_payload={
                    "message_id": "msg_1",
                    "from": "ci@example.com",
                    "subject": "Build status",
                    "snippet": "Build passed",
                    "received_at": "2026-12-07T12:00:00+00:00",
                },
            ),
        },
        reactions={
            "send_email": ReactionDefinition(
                name="send_email",
                description="Send an email via Gmail",
                output_keys=frozenset({"message_id"}),
                required_params=frozenset({"to", "subject", "body"}),
                sample_output={"message_id": "sent_1"},
            ),
            "create_event": ReactionDefinition(
                name="create_event",
                description="Create a Google Calendar event",
                output_keys=frozenset({"event_id"}),
                required_params=frozenset({"summary", "start_time", "end_time"}),
                sample_output={"event_id": "evt_1"},
            ),
        },
    ),
    "notion": ServiceDefinition(
        name="notion",
        display_name="Notion",
        auth_type="oauth2",
        execution_mode="microservice",
        actions={
            "new_database_item": ActionDefinition(
                name="new_database_item",
                description="Triggered when a new page is added to a Notion database",
                output_keys=frozenset({"page_id", "title", "status", "url", "created_at"}),
                required_params=frozenset({"database_id"}),
                trigger_types=("poll",),
                sample_payload={
                    "page_id": "page_1",
                    "title": "Release 1.0",
                    "status": "In Progress",
                    "url": "https://notion.so/page_1",
                    "created_at": "2026-12-07T12:00:00+00:00",
                },
            ),
        },
        reactions={
            "create_database_item": ReactionDefinition(
                name="create_database_item",
                description="Create a new entry in a Notion database",
                output_keys=frozenset({"page_id", "url"}),
                required_params=frozenset({"database_id", "title"}),
                sample_output={"page_id": "page_2", "url": "https://notion.so/page_2"},
            ),
        },
    ),
    "jenkins": ServiceDefinition(
        name="jenkins",
        display_name="Jenkins",
        auth_type="api_key",
        execution_mode="microservice",
        actions={
            "build_finished": ActionDefinition(
                name="build_finished",
                description="Triggered when a Jenkins build finishes",
                output_keys=frozenset({"job", "build_number", "status", "duration", "url"}),
                required_params=frozenset({"job_name"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "job": "area-main",
                    "build_number": 12,
                    "status": "FAILURE",
                    "duration": 45,
                    "url": "https://jenkins.example.com/job/area-main/12/",
                },
            ),
            "build_failed": ActionDefinition(
                name="build_failed",
                description="Triggered when a Jenkins build finishes with status FAILURE",
                output_keys=frozenset({"job", "build_number", "status", "duration", "url"}),
                required_params=frozenset({"job_name"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "job": "area-main",
                    "build_number": 12,
                    "status": "FAILURE",
                    "duration": 45,
                    "url": "https://jenkins.example.com/job/area-main/12/",
                },
            ),
            "build_unstable": ActionDefinition(
                name="build_unstable",
                description="Triggered when a Jenkins build finishes with status UNSTABLE",
                output_keys=frozenset({"job", "build_number", "status", "duration", "url"}),
                required_params=frozenset({"job_name"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "job": "area-main",
                    "build_number": 13,
                    "status": "UNSTABLE",
                    "duration": 38,
                    "url": "https://jenkins.example.com/job/area-main/13/",
                },
            ),
            "build_started": ActionDefinition(
                name="build_started",
                description="Triggered as soon as a Jenkins build starts",
                output_keys=frozenset({"job", "build_number", "status", "duration", "url"}),
                required_params=frozenset({"job_name"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "job": "area-main",
                    "build_number": 14,
                    "status": "BUILDING",
                    "duration": 0,
                    "url": "https://jenkins.example.com/job/area-main/14/",
                },
            ),
            "deployment_started": ActionDefinition(
                name="deployment_started",
                description="Triggered when a Jenkins deployment starts",
                output_keys=frozenset({"job", "build_number", "status", "duration", "url"}),
                required_params=frozenset({"job_name"}),
                trigger_types=("webhook", "poll"),
                sample_payload={
                    "job": "area-deploy",
                    "build_number": 5,
                    "status": "STARTED",
                    "duration": 0,
                    "url": "https://jenkins.example.com/job/area-deploy/5/",
                },
            ),
        },
        reactions={
            "trigger_job": ReactionDefinition(
                name="trigger_job",
                description="Trigger a Jenkins job",
                output_keys=frozenset({"queue_id", "job", "queue_url", "status_code"}),
                required_params=frozenset({"job_name"}),
                sample_output={
                    "queue_id": "42",
                    "job": "area-main",
                    "queue_url": "https://jenkins.example.com/queue/item/42/",
                    "status_code": 201,
                },
            ),
            "stop_build": ReactionDefinition(
                name="stop_build",
                description="Abort a running Jenkins build (specific build or lastBuild)",
                output_keys=frozenset({"job", "build_number", "stopped"}),
                required_params=frozenset({"job_name"}),
                sample_output={"job": "area-main", "build_number": "lastBuild", "stopped": True},
            ),
            "get_build_log": ReactionDefinition(
                name="get_build_log",
                description="Fetch the tail of the console log for a Jenkins build",
                output_keys=frozenset({"job", "build_number", "log_tail", "line_count"}),
                required_params=frozenset({"job_name"}),
                sample_output={
                    "job": "area-main",
                    "build_number": "lastBuild",
                    "log_tail": "ERROR: Build failed",
                    "line_count": 1,
                },
            ),
            "disable_job": ReactionDefinition(
                name="disable_job",
                description="Disable a Jenkins job so no further builds can run",
                output_keys=frozenset({"job", "enabled"}),
                required_params=frozenset({"job_name"}),
                sample_output={"job": "area-main", "enabled": False},
            ),
            "enable_job": ReactionDefinition(
                name="enable_job",
                description="Re-enable a previously disabled Jenkins job",
                output_keys=frozenset({"job", "enabled"}),
                required_params=frozenset({"job_name"}),
                sample_output={"job": "area-main", "enabled": True},
            ),
        },
    ),
}

# Backward-compatible flat dict view used by MVP-10 tests and simple callers.
SERVICE_CATALOG: dict[str, dict[str, Any]] = {
    svc.name: {
        "actions": {act.name: set(act.output_keys) for act in svc.actions.values()},
        "reactions": set(svc.reactions.keys()),
        "reaction_outputs": {react.name: set(react.output_keys) for react in svc.reactions.values()},
    }
    for svc in SERVICE_DEFINITIONS.values()
}


def get_service_definition(service_name: str) -> ServiceDefinition | None:
    """Return full ServiceDefinition for a registered service, or None."""
    return SERVICE_DEFINITIONS.get(service_name)
