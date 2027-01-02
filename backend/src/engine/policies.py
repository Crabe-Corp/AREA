from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import SecretStr

from src.ai.config import get_ai_settings
from src.ai.pii import redact_pii_text
from src.schemas.workflows import ErrorCode, RunStatus

MAX_WORKFLOW_NODES = 20
MAX_LOG_PAYLOAD_BYTES = 32_768
MAX_LOG_STRING_LEN = 2_048
MAX_INLINE_RETRY_WAIT_SEC = 2.0
DEFAULT_RUN_TIMEOUT_SEC = 60.0

SENSITIVE_KEY_TOKENS = (
    "token",
    "secret",
    "password",
    "passwd",
    "authorization",
    "api_key",
    "apikey",
    "webhook_url",
    "private_key",
    "cookie",
)

TRANSIENT_HTTP_STATUSES = frozenset({429, 502, 503, 504})
DEFINITIVE_HTTP_STATUSES = frozenset({400, 401, 403, 404, 422})


@dataclass(frozen=True)
class RetryPolicy:
    """Bounded retry configuration avoiding long blocking sleeps inside workers."""

    max_retries: int = 2
    base_delay_sec: float = 0.25
    max_inline_wait_sec: float = MAX_INLINE_RETRY_WAIT_SEC

    def compute_backoff(self, attempt: int) -> float:
        """Compute bounded exponential backoff for a 1-based failed attempt."""
        delay = self.base_delay_sec * (2 ** max(0, attempt - 1))
        return min(delay, self.max_inline_wait_sec)


@dataclass(frozen=True)
class TimeoutPolicy:
    """Double timeout budget protecting workers and HTTP handlers."""

    step_timeout_sec: float = 10.0
    run_timeout_sec: float = DEFAULT_RUN_TIMEOUT_SEC


@dataclass(frozen=True)
class UserCredentialRecord:
    """Decrypted user credentials for one external service (never logged)."""

    service: str
    credentials: dict[str, SecretStr] = field(default_factory=dict)
    scopes: list[str] = field(default_factory=list)
    expires_at: datetime | None = None
    revoked_at: datetime | None = None

    def to_plain_dict(self) -> dict[str, str]:
        """Unwrap secrets strictly at the outgoing connector boundary."""
        return {k: v.get_secret_value() for k, v in self.credentials.items()}


class ICredentialProvider(Protocol):
    """Abstraction decouple from MVP-09 / SEC-CRYPTO storage implementation."""

    async def get_credentials(self, user_id: UUID, service_name: str) -> UserCredentialRecord | None:
        """Return active user credentials for a service, or None if not connected."""
        ...


class IConnectorGateway(Protocol):
    """Abstraction over internal connector microservices on Epsilon_network."""

    async def check_health(self, service_name: str) -> bool:
        """Return True if the connector microservice responds 200 OK on /health."""
        ...

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        """Return /manifest JSON from a connector microservice, or None if unreachable."""
        ...

    async def verify_credentials(self, service_name: str, credentials: dict[str, Any]) -> dict[str, Any]:
        """Validate user credentials live against the target connector."""
        ...

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        """Execute a connector REAction with user credentials and resolved config."""
        ...


class IExecutionLogSink(Protocol):
    """Pluggable sink for persisting workflow execution logs (Postgres now, Redis/Prom later)."""

    async def record_run(
        self,
        *,
        area_id: UUID,
        hook_id: UUID | None,
        status: RunStatus,
        steps_count: int,
        trigger_payload: dict[str, Any],
        step_results: list[dict[str, Any]],
        error_code: ErrorCode | None,
        error_message: str | None,
        duration_ms: int,
        idempotency_key: str | None = None,
    ) -> int:
        """Persist a single atomic execution log entry and return its integer ID."""
        ...

    async def update_run(
        self,
        *,
        log_id: int,
        status: RunStatus,
        steps_count: int,
        step_results: list[dict[str, Any]],
        error_code: ErrorCode | None,
        error_message: str | None,
        duration_ms: int,
        idempotency_key: str | None = None,
    ) -> bool:
        """Update an existing pending/running execution log entry; returns True if found."""
        ...


def is_credential_expired(expires_at: datetime) -> bool:
    """Return True if expires_at is at or before the current UTC timestamp."""
    target = expires_at if expires_at.tzinfo is not None else expires_at.replace(tzinfo=UTC)
    return target <= datetime.now(UTC)


def map_run_status_to_db(status: RunStatus) -> Literal["pending", "run", "ok", "err"]:
    """Map API RunStatus onto PostgreSQL execution_logs CHECK constraint values."""
    mapping: dict[RunStatus, Literal["pending", "run", "ok", "err"]] = {
        "pending": "pending",
        "running": "run",
        "success": "ok",
        "skipped": "ok",
        "failed": "err",
        "deferred": "err",
    }
    return mapping[status]


def map_db_status_to_api(db_status: str, step_results: list[dict[str, Any]] | None) -> RunStatus:
    """Restore full API RunStatus from DB status + structured metadata entry if present."""
    if step_results:
        for entry in step_results:
            if isinstance(entry, dict) and entry.get("node_type") == "run_meta":
                outcome = entry.get("outcome")
                if outcome in ("pending", "running", "success", "failed", "skipped", "deferred"):
                    return outcome
    fallback: dict[str, RunStatus] = {
        "pending": "pending",
        "run": "running",
        "ok": "success",
        "err": "failed",
    }
    return fallback.get(db_status, "failed")


def map_http_status_to_error_code(status_code: int) -> ErrorCode:
    """Map an upstream connector HTTP status code to a stable Workflow ErrorCode."""
    mapping: dict[int, ErrorCode] = {
        401: "CREDENTIAL_INVALID",
        403: "UPSTREAM_FORBIDDEN",
        404: "UPSTREAM_NOT_FOUND",
        422: "INVALID_PARAM_FORMAT",
        429: "UPSTREAM_RATE_LIMITED",
        504: "STEP_TIMEOUT",
    }
    return mapping.get(status_code, "UPSTREAM_ERROR")


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(tok in lowered for tok in SENSITIVE_KEY_TOKENS)


def sanitize_and_cap(
    value: Any,
    max_str_len: int = MAX_LOG_STRING_LEN,
    _depth: int = 0,
    *,
    redact_pii: bool | None = None,
) -> Any:
    """Recursively mask sensitive keys, redact plaintext PII, and cap string sizes before persisting logs."""
    should_redact_pii = get_ai_settings().ai_guard_log_redaction if redact_pii is None else redact_pii
    if _depth > 8:
        return "[truncated-depth]"
    if isinstance(value, SecretStr):
        return "***"
    if isinstance(value, str):
        cleaned = redact_pii_text(value) if should_redact_pii else value
        if len(cleaned) > max_str_len:
            return cleaned[:max_str_len] + "...[truncated]"
        return cleaned
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for k, v in list(value.items())[:100]:
            key_str = str(k)
            if _is_sensitive_key(key_str):
                sanitized[key_str] = "***"
            else:
                sanitized[key_str] = sanitize_and_cap(
                    v,
                    max_str_len=max_str_len,
                    _depth=_depth + 1,
                    redact_pii=should_redact_pii,
                )
        return sanitized
    if isinstance(value, list):
        return [
            sanitize_and_cap(
                item,
                max_str_len=max_str_len,
                _depth=_depth + 1,
                redact_pii=should_redact_pii,
            )
            for item in value[:100]
        ]
    return value
