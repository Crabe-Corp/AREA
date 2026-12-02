from typing import Any

SERVICE_CATALOG: dict[str, dict[str, Any]] = {
    "github": {
        "actions": {
            "pull_request_opened": {"repo", "number", "title", "author", "branch", "url"},
            "issue_created": {"repo", "number", "title", "author", "branch", "url"},
        },
        "reactions": {"create_issue", "comment_pr_or_issue"},
    },
    "discord": {
        "actions": {
            "new_message": {"message_id", "content", "author", "channel_id", "created_at"},
        },
        "reactions": {"send_message"},
    },
    "google": {
        "actions": {
            "new_email": {"message_id", "from", "subject", "snippet", "received_at"},
        },
        "reactions": {"send_email", "create_event"},
    },
    "notion": {
        "actions": {
            "new_database_item": {"page_id", "title", "status", "url", "created_at"},
        },
        "reactions": {"create_database_item"},
    },
    "jenkins": {
        "actions": {
            "build_finished": {"job", "build_number", "status", "duration", "url"},
            "deployment_started": {"job", "build_number", "status", "url"},
        },
        "reactions": {"trigger_job"},
    },
}
