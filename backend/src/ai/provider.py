import hashlib
import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import httpx

from src.ai.config import AISettings
from src.ai.errors import AICredentialError, AIProviderError

SUPPORTED_PROVIDERS = frozenset({"openai", "gemini", "anthropic", "openai_compatible", "deterministic"})
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_BLOCKED_HOSTS = frozenset({"169.254.169.254", "metadata.google.internal"})


def validate_provider_base_url(raw_url: str) -> str:
    """Validate a user-supplied LLM base URL (http/https only, blocks cloud metadata)."""
    cleaned = raw_url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise AICredentialError("AI base_url must be a valid http or https URL.", status_code=422)
    if parsed.username is not None or parsed.password is not None:
        raise AICredentialError("AI base_url must not embed credentials.", status_code=422)
    if parsed.hostname.lower() in _BLOCKED_HOSTS:
        raise AICredentialError("AI base_url targets a blocked metadata host.", status_code=422)
    return cleaned


@dataclass(frozen=True)
class LLMRequest:
    """Normalized provider-agnostic LLM prompt request."""

    provider: str
    model: str
    prompt: str
    system_prompt: str = ""
    max_tokens: int = 512
    temperature: float = 0.0
    output_keys: tuple[str, ...] = ()
    base_url: str | None = None


@dataclass(frozen=True)
class LLMResponse:
    """Normalized provider-agnostic LLM response."""

    text: str
    provider: str
    model: str
    structured: dict[str, Any] = field(default_factory=dict)
    tokens_used: int = 0


def _build_structured_system_prompt(system_prompt: str, output_keys: tuple[str, ...]) -> str:
    if not output_keys:
        return system_prompt
    keys_csv = ", ".join(f'"{k}"' for k in output_keys)
    instruction = f"Return ONLY a valid JSON object containing exactly these keys: {keys_csv}."
    return f"{system_prompt.strip()}\n{instruction}".strip() if system_prompt.strip() else instruction


def _extract_structured_fields(text: str, output_keys: tuple[str, ...]) -> dict[str, Any]:
    if not output_keys:
        return {}
    candidate = text.strip()
    fence_match = _JSON_FENCE_RE.search(candidate)
    if fence_match:
        candidate = fence_match.group(1)
    try:
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return {k: parsed.get(k, "") for k in output_keys}
    except json.JSONDecodeError:
        pass
    return {k: text if idx == 0 else "" for idx, k in enumerate(output_keys)}


class ILLMProvider(ABC):
    """Abstract interface for LLM providers (real HTTP adapters & offline deterministic mode)."""

    name: str

    @abstractmethod
    def build_preview(self, req: LLMRequest) -> dict[str, Any]:
        """Build a sanitized request preview for dry-run mode (never contains raw API keys)."""

    @abstractmethod
    async def generate(
        self,
        req: LLMRequest,
        api_key: str,
        *,
        http_client: httpx.AsyncClient,
        timeout_sec: float,
    ) -> LLMResponse:
        """Execute the LLM request and return a normalized LLMResponse."""


class DeterministicLLMProvider(ILLMProvider):
    """100% offline, reproducible LLM provider for testing, CI, and deterministic jury demos."""

    name = "deterministic"

    def build_preview(self, req: LLMRequest) -> dict[str, Any]:
        return {
            "provider": self.name,
            "model": req.model or "deterministic-v1",
            "endpoint": "offline://deterministic",
            "headers": {"Authorization": "***REDACTED***"},
            "body": {
                "system_prompt": _build_structured_system_prompt(req.system_prompt, req.output_keys),
                "prompt": req.prompt,
                "max_tokens": req.max_tokens,
                "temperature": req.temperature,
                "output_keys": list(req.output_keys),
            },
        }

    async def generate(
        self,
        req: LLMRequest,
        api_key: str,
        *,
        http_client: httpx.AsyncClient,
        timeout_sec: float,
    ) -> LLMResponse:
        del api_key, http_client, timeout_sec
        digest = hashlib.sha256(f"{req.system_prompt}|{req.prompt}".encode()).hexdigest()[:12]
        snippet = " ".join(req.prompt.split())[:140]
        lower = req.prompt.lower()
        severity = "high" if any(w in lower for w in ("fail", "error", "critical", "down", "crash")) else "normal"

        structured: dict[str, Any] = {}
        for key in req.output_keys:
            if key in {"severity", "priority", "level"}:
                structured[key] = severity
            elif key in {"category", "label", "tag"}:
                structured[key] = "incident" if severity == "high" else "info"
            elif key in {"summary", "title"}:
                structured[key] = f"[deterministic:{digest}] {snippet}"
            else:
                structured[key] = f"{key}:{digest}:{snippet[:60]}"

        text = json.dumps(structured, sort_keys=True) if structured else f"[deterministic:{digest}] {snippet}"
        return LLMResponse(
            text=text,
            provider=self.name,
            model=req.model or "deterministic-v1",
            structured=structured,
            tokens_used=max(1, len(req.prompt) // 4),
        )


class OpenAICompatibleProvider(ILLMProvider):
    """Adapter for OpenAI (ChatGPT) and any OpenAI-compatible API (Groq, Mistral, OpenRouter, Ollama)."""

    def __init__(self, *, name: str = "openai", default_base_url: str = "https://api.openai.com/v1") -> None:
        self.name = name
        self._default_base_url = default_base_url.rstrip("/")

    def _endpoint(self, req: LLMRequest) -> str:
        base = validate_provider_base_url(req.base_url) if req.base_url else self._default_base_url
        return f"{base}/chat/completions"

    def _body(self, req: LLMRequest) -> dict[str, Any]:
        messages: list[dict[str, str]] = []
        sys_prompt = _build_structured_system_prompt(req.system_prompt, req.output_keys)
        if sys_prompt:
            messages.append({"role": "system", "content": sys_prompt})
        messages.append({"role": "user", "content": req.prompt})
        return {
            "model": req.model,
            "messages": messages,
            "max_tokens": req.max_tokens,
            "temperature": req.temperature,
        }

    def build_preview(self, req: LLMRequest) -> dict[str, Any]:
        return {
            "provider": self.name,
            "model": req.model,
            "endpoint": self._endpoint(req),
            "headers": {"Authorization": "Bearer ***REDACTED***", "Content-Type": "application/json"},
            "body": self._body(req),
        }

    async def generate(
        self,
        req: LLMRequest,
        api_key: str,
        *,
        http_client: httpx.AsyncClient,
        timeout_sec: float,
    ) -> LLMResponse:
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        resp = await http_client.post(
            self._endpoint(req),
            headers=headers,
            json=self._body(req),
            timeout=timeout_sec,
        )
        _raise_for_upstream_error(resp, self.name)
        data = resp.json()
        choices = data.get("choices") or []
        text = str((choices[0].get("message") or {}).get("content") or "") if choices else ""
        usage = data.get("usage") or {}
        return LLMResponse(
            text=text,
            provider=self.name,
            model=str(data.get("model") or req.model),
            structured=_extract_structured_fields(text, req.output_keys),
            tokens_used=int(usage.get("total_tokens") or 0),
        )


class GeminiProvider(ILLMProvider):
    """Adapter for Google Gemini REST API (generativelanguage.googleapis.com)."""

    name = "gemini"

    def __init__(self, *, default_base_url: str = "https://generativelanguage.googleapis.com/v1beta") -> None:
        self._default_base_url = default_base_url.rstrip("/")

    def _endpoint(self, req: LLMRequest) -> str:
        base = validate_provider_base_url(req.base_url) if req.base_url else self._default_base_url
        return f"{base}/models/{req.model}:generateContent"

    def _body(self, req: LLMRequest) -> dict[str, Any]:
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": req.prompt}]}],
            "generationConfig": {
                "maxOutputTokens": req.max_tokens,
                "temperature": req.temperature,
            },
        }
        sys_prompt = _build_structured_system_prompt(req.system_prompt, req.output_keys)
        if sys_prompt:
            body["systemInstruction"] = {"parts": [{"text": sys_prompt}]}
        return body

    def build_preview(self, req: LLMRequest) -> dict[str, Any]:
        return {
            "provider": self.name,
            "model": req.model,
            "endpoint": self._endpoint(req),
            "headers": {"x-goog-api-key": "***REDACTED***", "Content-Type": "application/json"},
            "body": self._body(req),
        }

    async def generate(
        self,
        req: LLMRequest,
        api_key: str,
        *,
        http_client: httpx.AsyncClient,
        timeout_sec: float,
    ) -> LLMResponse:
        resp = await http_client.post(
            self._endpoint(req),
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=self._body(req),
            timeout=timeout_sec,
        )
        _raise_for_upstream_error(resp, self.name)
        data = resp.json()
        candidates = data.get("candidates") or []
        parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
        text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
        usage = data.get("usageMetadata") or {}
        return LLMResponse(
            text=text,
            provider=self.name,
            model=req.model,
            structured=_extract_structured_fields(text, req.output_keys),
            tokens_used=int(usage.get("totalTokenCount") or 0),
        )


class AnthropicProvider(ILLMProvider):
    """Adapter for Anthropic Claude Messages API (api.anthropic.com/v1/messages)."""

    name = "anthropic"

    def __init__(self, *, default_base_url: str = "https://api.anthropic.com/v1") -> None:
        self._default_base_url = default_base_url.rstrip("/")

    def _endpoint(self, req: LLMRequest) -> str:
        base = validate_provider_base_url(req.base_url) if req.base_url else self._default_base_url
        return f"{base}/messages"

    def _body(self, req: LLMRequest) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": req.model,
            "max_tokens": req.max_tokens,
            "temperature": req.temperature,
            "messages": [{"role": "user", "content": req.prompt}],
        }
        sys_prompt = _build_structured_system_prompt(req.system_prompt, req.output_keys)
        if sys_prompt:
            body["system"] = sys_prompt
        return body

    def build_preview(self, req: LLMRequest) -> dict[str, Any]:
        return {
            "provider": self.name,
            "model": req.model,
            "endpoint": self._endpoint(req),
            "headers": {
                "x-api-key": "***REDACTED***",
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            "body": self._body(req),
        }

    async def generate(
        self,
        req: LLMRequest,
        api_key: str,
        *,
        http_client: httpx.AsyncClient,
        timeout_sec: float,
    ) -> LLMResponse:
        resp = await http_client.post(
            self._endpoint(req),
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json=self._body(req),
            timeout=timeout_sec,
        )
        _raise_for_upstream_error(resp, self.name)
        data = resp.json()
        blocks = data.get("content") or []
        text = "".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        usage = data.get("usage") or {}
        tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
        return LLMResponse(
            text=text,
            provider=self.name,
            model=str(data.get("model") or req.model),
            structured=_extract_structured_fields(text, req.output_keys),
            tokens_used=tokens,
        )


def _raise_for_upstream_error(response: httpx.Response, provider: str) -> None:
    if response.status_code < 400:
        return
    if response.status_code in {401, 403}:
        raise AICredentialError(f"AI provider '{provider}' rejected the user API key ({response.status_code}).")
    if response.status_code == 429:
        raise AIProviderError(f"AI provider '{provider}' rate limit exceeded (429).", status_code=429)
    raise AIProviderError(
        f"AI provider '{provider}' returned HTTP {response.status_code}.",
        status_code=502 if response.status_code >= 500 else response.status_code,
    )


def resolve_provider(provider_name: str, settings: AISettings) -> ILLMProvider:
    """Resolve an ILLMProvider instance from provider name and runtime AISettings."""
    normalized = provider_name.strip().lower()
    if settings.ai_mode == "deterministic" or normalized == "deterministic":
        return DeterministicLLMProvider()
    if normalized == "gemini":
        return GeminiProvider(default_base_url=settings.ai_default_gemini_base_url)
    if normalized in {"anthropic", "claude"}:
        return AnthropicProvider(default_base_url=settings.ai_default_anthropic_base_url)
    if normalized in {"openai", "chatgpt"}:
        return OpenAICompatibleProvider(name="openai", default_base_url=settings.ai_default_openai_base_url)
    if normalized == "openai_compatible":
        return OpenAICompatibleProvider(
            name="openai_compatible",
            default_base_url=settings.ai_default_openai_base_url,
        )
    raise AICredentialError(
        f"Unsupported AI provider '{provider_name}'. Supported: gemini, anthropic, openai, openai_compatible.",
        status_code=422,
    )


def default_model_for(provider_name: str, settings: AISettings) -> str:
    """Return the default model name for a provider when the user doesn't specify one."""
    normalized = provider_name.strip().lower()
    if normalized == "deterministic" or settings.ai_mode == "deterministic":
        return "deterministic-v1"
    if normalized == "gemini":
        return settings.ai_default_gemini_model
    if normalized in {"anthropic", "claude"}:
        return settings.ai_default_anthropic_model
    return settings.ai_default_openai_model
