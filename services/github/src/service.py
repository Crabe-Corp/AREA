import hashlib
import json
from typing import Any

from fastapi import HTTPException, status
from pydantic import ValidationError

from src.client import GitHubRestClient
from src.schemas import (
    CommentPrOrIssueReactionConfig,
    CreateIssueReactionConfig,
    ExecuteReactionRequest,
    ExecuteReactionResponse,
    GitHubCredentials,
    IssueActionConfig,
    ManifestAction,
    ManifestParameter,
    ManifestReaction,
    PollActionRequest,
    PollActionResponse,
    PullRequestActionConfig,
    ServiceManifest,
    TriggerEvent,
    VerifyCredentialsResponse,
    WebhookParseRequest,
    WebhookParseResponse,
)
from src.security import verify_github_webhook_signature

PUBLISHED_TRIGGER_KEYS = ["repo", "number", "title", "author", "branch", "url"]
HANDLED_PR_WEBHOOK_ACTIONS = frozenset({"opened", "reopened", "synchronize"})
HANDLED_ISSUE_WEBHOOK_ACTIONS = frozenset({"opened", "labeled"})


def build_manifest() -> ServiceManifest:
    """Return the official GitHub service discovery manifest (aligned with backend catalog)."""
    return ServiceManifest(
        name="github",
        display_name="GitHub",
        auth_type="oauth2",
        actions=[
            ManifestAction(
                name="pull_request_opened",
                description="Triggered when a Pull Request is opened, reopened, or synchronized",
                trigger_types=["webhook", "poll"],
                parameters=[
                    ManifestParameter(name="owner", description="Repository owner/org", type="string", required=True),
                    ManifestParameter(name="repo", description="Repository name", type="string", required=True),
                    ManifestParameter(
                        name="base_branch",
                        description="Optional base branch filter (e.g. main)",
                        type="string",
                        required=False,
                    ),
                ],
                output_keys=PUBLISHED_TRIGGER_KEYS,
            ),
            ManifestAction(
                name="issue_created",
                description="Triggered when an Issue is created or labeled",
                trigger_types=["webhook", "poll"],
                parameters=[
                    ManifestParameter(name="owner", description="Repository owner/org", type="string", required=True),
                    ManifestParameter(name="repo", description="Repository name", type="string", required=True),
                    ManifestParameter(
                        name="label",
                        description="Optional label filter (e.g. bug)",
                        type="string",
                        required=False,
                    ),
                ],
                output_keys=PUBLISHED_TRIGGER_KEYS,
            ),
        ],
        reactions=[
            ManifestReaction(
                name="create_issue",
                description="Create a new GitHub Issue in a repository",
                parameters=[
                    ManifestParameter(name="owner", description="Repository owner/org", type="string", required=True),
                    ManifestParameter(name="repo", description="Repository name", type="string", required=True),
                    ManifestParameter(name="title", description="Issue title", type="string", required=True),
                    ManifestParameter(name="body", description="Optional issue body", type="string", required=False),
                    ManifestParameter(
                        name="labels",
                        description="Optional list of label names",
                        type="array",
                        required=False,
                    ),
                ],
                output_keys=["issue_number", "issue_url", "title", "state"],
            ),
            ManifestReaction(
                name="comment_pr_or_issue",
                description="Post a comment on a GitHub Pull Request or Issue",
                parameters=[
                    ManifestParameter(name="owner", description="Repository owner/org", type="string", required=True),
                    ManifestParameter(name="repo", description="Repository name", type="string", required=True),
                    ManifestParameter(name="number", description="PR or Issue number", type="integer", required=True),
                    ManifestParameter(name="body", description="Comment markdown body", type="string", required=True),
                ],
                output_keys=["comment_id", "comment_url"],
            ),
        ],
    )


def _format_validation_error(exc: ValidationError) -> list[dict[str, Any]]:
    return [
        {"loc": list(err["loc"]), "msg": err["msg"], "type": err["type"]}
        for err in exc.errors(include_context=False)
    ]


def _compute_event_hash(action_name: str, repo_full_name: str, event_id: str) -> str:
    return hashlib.sha256(f"github:{action_name}:{repo_full_name}:{event_id}".encode()).hexdigest()


def _parse_cursor(cursor: str | None) -> tuple[str, str] | None:
    if not cursor or "|" not in cursor:
        return None
    ts, seen_id = cursor.split("|", 1)
    return ts, seen_id


def _is_newer_than_cursor(item_ts: str, item_event_id: str, parsed_cursor: tuple[str, str] | None) -> bool:
    if parsed_cursor is None:
        return True
    cursor_ts, cursor_event_id = parsed_cursor
    if item_ts > cursor_ts:
        return True
    return item_ts == cursor_ts and item_event_id != cursor_event_id


def _normalize_pr_event(pr: dict[str, Any], repo_full_name: str, event_id: str) -> TriggerEvent:
    user_obj = pr.get("user") or {}
    head_obj = pr.get("head") or {}
    base_obj = pr.get("base") or {}
    branch = str(head_obj.get("ref") or base_obj.get("ref") or "")
    return TriggerEvent(
        event_id=event_id,
        event_hash=_compute_event_hash("pull_request_opened", repo_full_name, event_id),
        payload={
            "repo": repo_full_name,
            "number": int(pr.get("number", 0)),
            "title": str(pr.get("title") or ""),
            "author": str(user_obj.get("login") or "unknown"),
            "branch": branch,
            "url": str(pr.get("html_url") or ""),
        },
    )


def _normalize_issue_event(issue: dict[str, Any], repo_full_name: str, event_id: str) -> TriggerEvent:
    user_obj = issue.get("user") or {}
    return TriggerEvent(
        event_id=event_id,
        event_hash=_compute_event_hash("issue_created", repo_full_name, event_id),
        payload={
            "repo": repo_full_name,
            "number": int(issue.get("number", 0)),
            "title": str(issue.get("title") or ""),
            "author": str(user_obj.get("login") or "unknown"),
            "branch": "",
            "url": str(issue.get("html_url") or ""),
        },
    )


class GitHubConnectorService:
    """Orchestrates GitHub polling, webhook verification, REActions, and user token checks."""

    def __init__(self, client: GitHubRestClient) -> None:
        self._client = client

    def _require_access_token(self, credentials: GitHubCredentials, context: str) -> str:
        if credentials.access_token is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"credentials.access_token is required for {context}.",
            )
        return credentials.access_token.get_secret_value()

    async def verify_credentials(self, credentials: GitHubCredentials) -> VerifyCredentialsResponse:
        """Verify a user-configured GitHub OAuth2/PAT token via GET /user."""
        token = self._require_access_token(credentials, "verifying GitHub credentials")
        user_data, scopes = await self._client.get_authenticated_user(token)
        return VerifyCredentialsResponse(
            valid=True,
            user_id=str(user_data.get("id", "")),
            login=str(user_data.get("login", "")),
            scopes=scopes,
        )

    async def poll_pull_requests(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a repository for newly opened or synchronized Pull Requests."""
        token = self._require_access_token(request.credentials, "github.pull_request_opened")
        try:
            config = PullRequestActionConfig.model_validate(request.config)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=_format_validation_error(exc),
            ) from exc

        pulls = await self._client.list_pull_requests(
            access_token=token,
            owner=config.owner,
            repo=config.repo,
            base_branch=config.base_branch,
            per_page=config.limit,
        )
        if not pulls:
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        repo_full_name = f"{config.owner}/{config.repo}"
        ordered = sorted(pulls, key=lambda pr: (str(pr.get("updated_at") or ""), int(pr.get("id", 0))))
        latest = ordered[-1]
        latest_sha = str((latest.get("head") or {}).get("sha") or "")
        latest_event_id = f"{latest['id']}:{latest_sha}"
        latest_cursor = f"{latest.get('updated_at', '')}|{latest_event_id}"

        if request.cursor is None and config.bootstrap_latest:
            return PollActionResponse(
                events=[],
                next_cursor=latest_cursor,
                last_event_hash=_compute_event_hash("pull_request_opened", repo_full_name, latest_event_id),
            )

        parsed_cursor = _parse_cursor(request.cursor)
        events: list[TriggerEvent] = []
        for pr in ordered:
            head_sha = str((pr.get("head") or {}).get("sha") or "")
            event_id = f"{pr['id']}:{head_sha}"
            item_ts = str(pr.get("updated_at") or "")
            if not _is_newer_than_cursor(item_ts, event_id, parsed_cursor):
                continue
            event = _normalize_pr_event(pr, repo_full_name, event_id)
            if event.event_hash == request.last_event_hash:
                continue
            events.append(event)

        last_hash = events[-1].event_hash if events else request.last_event_hash
        return PollActionResponse(events=events, next_cursor=latest_cursor, last_event_hash=last_hash)

    async def poll_issues(self, request: PollActionRequest) -> PollActionResponse:
        """Poll a repository for newly created Issues (excluding Pull Requests)."""
        token = self._require_access_token(request.credentials, "github.issue_created")
        try:
            config = IssueActionConfig.model_validate(request.config)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=_format_validation_error(exc),
            ) from exc

        raw_items = await self._client.list_issues(
            access_token=token,
            owner=config.owner,
            repo=config.repo,
            label=config.label,
            per_page=config.limit,
        )
        issues = [item for item in raw_items if "pull_request" not in item]
        if not issues:
            return PollActionResponse(events=[], next_cursor=request.cursor, last_event_hash=request.last_event_hash)

        repo_full_name = f"{config.owner}/{config.repo}"
        ordered = sorted(issues, key=lambda item: (str(item.get("created_at") or ""), int(item.get("id", 0))))
        latest = ordered[-1]
        latest_event_id = f"{latest['id']}:{latest.get('created_at', '')}"
        latest_cursor = f"{latest.get('created_at', '')}|{latest_event_id}"

        if request.cursor is None and config.bootstrap_latest:
            return PollActionResponse(
                events=[],
                next_cursor=latest_cursor,
                last_event_hash=_compute_event_hash("issue_created", repo_full_name, latest_event_id),
            )

        parsed_cursor = _parse_cursor(request.cursor)
        events: list[TriggerEvent] = []
        for issue in ordered:
            item_ts = str(issue.get("created_at") or "")
            event_id = f"{issue['id']}:{item_ts}"
            if not _is_newer_than_cursor(item_ts, event_id, parsed_cursor):
                continue
            event = _normalize_issue_event(issue, repo_full_name, event_id)
            if event.event_hash == request.last_event_hash:
                continue
            events.append(event)

        last_hash = events[-1].event_hash if events else request.last_event_hash
        return PollActionResponse(events=events, next_cursor=latest_cursor, last_event_hash=last_hash)

    def parse_webhook(self, request: WebhookParseRequest) -> WebhookParseResponse:
        """Verify X-Hub-Signature-256 and normalize supported GitHub webhook events."""
        raw_bytes = request.raw_body.encode()
        if not verify_github_webhook_signature(
            raw_body=raw_bytes,
            signature_header=request.signature_256,
            webhook_secret=request.webhook_secret.get_secret_value(),
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing GitHub X-Hub-Signature-256 signature.",
            )

        try:
            body = json.loads(request.raw_body)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Webhook payload is not valid JSON.",
            ) from exc

        if request.event_type == "ping":
            return WebhookParseResponse(handled=True, message="Webhook ping acknowledged.")

        repo_obj = body.get("repository") or {}
        repo_full_name = str(repo_obj.get("full_name") or "")
        gh_action = str(body.get("action") or "")

        if request.event_type == "pull_request" and gh_action in HANDLED_PR_WEBHOOK_ACTIONS:
            pr = body.get("pull_request") or {}
            head_sha = str((pr.get("head") or {}).get("sha") or "")
            event_id = request.delivery_id or f"{pr.get('id', '')}:{head_sha}"
            return WebhookParseResponse(
                handled=True,
                action="pull_request_opened",
                event=_normalize_pr_event(pr, repo_full_name, event_id),
            )

        if request.event_type == "issues" and gh_action in HANDLED_ISSUE_WEBHOOK_ACTIONS:
            issue = body.get("issue") or {}
            event_id = request.delivery_id or f"{issue.get('id', '')}:{gh_action}"
            return WebhookParseResponse(
                handled=True,
                action="issue_created",
                event=_normalize_issue_event(issue, repo_full_name, event_id),
            )

        return WebhookParseResponse(
            handled=False,
            message=f"Ignored GitHub event '{request.event_type}' (action='{gh_action}').",
        )

    async def execute_create_issue(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Create a GitHub issue using the user's OAuth2/PAT token."""
        token = self._require_access_token(request.credentials, "github.create_issue")
        try:
            config = CreateIssueReactionConfig.model_validate(request.config)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=_format_validation_error(exc),
            ) from exc

        payload: dict[str, Any] = {"title": config.title}
        if config.body is not None:
            payload["body"] = config.body
        if config.labels:
            payload["labels"] = config.labels

        result = await self._client.create_issue(
            access_token=token,
            owner=config.owner,
            repo=config.repo,
            payload=payload,
        )
        issue_id = str(result.get("id", "")) or None
        return ExecuteReactionResponse(
            status="success",
            external_id=issue_id,
            output={
                "issue_number": int(result.get("number", 0)),
                "issue_url": str(result.get("html_url") or ""),
                "title": str(result.get("title") or config.title),
                "state": str(result.get("state") or "open"),
            },
        )

    async def execute_comment_pr_or_issue(self, request: ExecuteReactionRequest) -> ExecuteReactionResponse:
        """Comment on a GitHub Pull Request or Issue using the user's OAuth2/PAT token."""
        token = self._require_access_token(request.credentials, "github.comment_pr_or_issue")
        try:
            config = CommentPrOrIssueReactionConfig.model_validate(request.config)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=_format_validation_error(exc),
            ) from exc

        result = await self._client.comment_issue(
            access_token=token,
            owner=config.owner,
            repo=config.repo,
            number=config.number,
            body=config.body,
        )
        comment_id = str(result.get("id", "")) or None
        return ExecuteReactionResponse(
            status="success",
            external_id=comment_id,
            output={
                "comment_id": comment_id or "",
                "comment_url": str(result.get("html_url") or ""),
            },
        )
