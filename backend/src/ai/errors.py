class AINodeError(Exception):
    """Base error for AI-NODE execution with structured HTTP-like status and code."""

    def __init__(self, message: str, *, status_code: int = 400, error_code: str = "AI_ERROR") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class AICredentialError(AINodeError):
    """Raised when user AI credentials are missing, malformed, or rejected upstream."""

    def __init__(self, message: str, *, status_code: int = 401) -> None:
        super().__init__(message, status_code=status_code, error_code="AI_CREDENTIAL_ERROR")


class AIInputTooLargeError(AINodeError):
    """Raised when the prompt exceeds the configured max input size."""

    def __init__(self, length: int, limit: int) -> None:
        super().__init__(
            f"AI input size ({length} chars) exceeds configured limit ({limit} chars).",
            status_code=413,
            error_code="AI_INPUT_TOO_LARGE",
        )


class AIQuotaExceededError(AINodeError):
    """Raised when a user exceeds their configured daily AI call quota."""

    def __init__(self, limit: int) -> None:
        super().__init__(
            f"Daily AI quota exceeded ({limit} calls/day). Try again tomorrow or raise AI_DAILY_QUOTA_PER_USER.",
            status_code=429,
            error_code="AI_QUOTA_EXCEEDED",
        )


class AIProviderError(AINodeError):
    """Raised when an upstream LLM provider call fails (without leaking secrets)."""

    def __init__(self, message: str, *, status_code: int = 502) -> None:
        super().__init__(message, status_code=status_code, error_code="AI_PROVIDER_ERROR")


class AIPromptInjectionError(AINodeError):
    """Raised when AI-GUARD blocks a prompt-injection or jailbreak attempt."""

    def __init__(self, categories: tuple[str, ...], *, risk_score: int = 0) -> None:
        joined = ", ".join(categories) if categories else "unknown"
        super().__init__(
            f"Prompt blocked by AI-GUARD (detected: {joined}).",
            status_code=422,
            error_code="AI_PROMPT_INJECTION_DETECTED",
        )
        self.categories = categories
        self.risk_score = risk_score
