import hashlib
from typing import Any

import httpx

from src.ai.cache import AICache
from src.ai.config import AISettings, get_ai_settings
from src.ai.errors import AICredentialError, AIInputTooLargeError
from src.ai.provider import LLMRequest, default_model_for, resolve_provider
from src.ai.quota import AIQuotaTracker
from src.engine.registry import BaseReaction, BaseService, ServiceRegistry
from src.security.ssrf import SSRFProtectedTransport

_DEFAULT_CACHE = AICache()
_DEFAULT_QUOTA = AIQuotaTracker()
_INJECTED_HTTP_CLIENT: httpx.AsyncClient | None = None


def configure_ai_runtime(
    *,
    cache: AICache | None = None,
    quota: AIQuotaTracker | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> None:
    """Allow dependency injection of cache, quota tracker, and AsyncClient (e.g., Redis or MockTransport)."""
    global _DEFAULT_CACHE, _DEFAULT_QUOTA, _INJECTED_HTTP_CLIENT
    if cache is not None:
        _DEFAULT_CACHE = cache
    if quota is not None:
        _DEFAULT_QUOTA = quota
    _INJECTED_HTTP_CLIENT = http_client


def _normalize_output_keys(raw: Any) -> tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str):
        return tuple(k.strip() for k in raw.split(",") if k.strip())
    if isinstance(raw, list):
        return tuple(str(k).strip() for k in raw if str(k).strip())
    return ()


def _resolve_user_credentials(
    credentials: dict[str, Any],
    settings: AISettings,
) -> tuple[str, str, str | None, str | None]:
    """Extract per-user encrypted AI credentials (never reads LLM keys from server .env)."""
    provider_name = str(credentials.get("provider") or "").strip().lower()
    api_key = str(credentials.get("api_key") or credentials.get("api_token") or "").strip()
    base_url = str(credentials.get("base_url") or "").strip() or None
    default_model = str(credentials.get("model") or "").strip() or None

    if settings.ai_mode == "deterministic":
        return (provider_name or "deterministic", api_key, base_url, default_model)

    if not provider_name:
        provider_name = "openai_compatible" if base_url else "openai"
    if not api_key and provider_name != "deterministic":
        raise AICredentialError(
            "No user AI API key configured. Add your personal LLM key in Services -> AI.",
            status_code=401,
        )
    return (provider_name, api_key, base_url, default_model)


def _user_quota_scope(credentials: dict[str, Any], provider_name: str) -> str:
    """Build a non-reversible quota bucket identifier without storing raw API keys in Redis."""
    user_id = credentials.get("_user_id")
    if user_id:
        return str(user_id)
    api_key = str(credentials.get("api_key") or credentials.get("api_token") or "anonymous")
    return hashlib.sha256(f"{provider_name}:{api_key}".encode()).hexdigest()[:24]


async def _run_llm_request(
    *,
    credentials: dict[str, Any],
    prompt: str,
    system_prompt: str,
    model_override: str | None,
    max_tokens_raw: Any,
    temperature_raw: Any,
    output_keys: tuple[str, ...],
    dry_run: bool,
    timeout_sec: float | None,
    settings: AISettings | None = None,
) -> dict[str, Any]:
    cfg = settings or get_ai_settings()
    total_input_len = len(prompt) + len(system_prompt)
    if total_input_len > cfg.ai_max_input_chars:
        raise AIInputTooLargeError(total_input_len, cfg.ai_max_input_chars)

    provider_name, api_key, base_url, cred_model = _resolve_user_credentials(credentials, cfg)
    provider = resolve_provider(provider_name, cfg)
    model = (model_override or cred_model or default_model_for(provider_name, cfg)).strip()

    requested_tokens = int(max_tokens_raw) if max_tokens_raw is not None else cfg.ai_max_output_tokens
    bounded_tokens = max(1, min(requested_tokens, cfg.ai_max_output_tokens))
    temperature = float(temperature_raw) if temperature_raw is not None else 0.0
    effective_timeout = min(timeout_sec, cfg.ai_timeout_sec) if timeout_sec is not None else cfg.ai_timeout_sec

    req = LLMRequest(
        provider=provider.name,
        model=model,
        prompt=prompt,
        system_prompt=system_prompt,
        max_tokens=bounded_tokens,
        temperature=temperature,
        output_keys=output_keys,
        base_url=base_url,
    )
    preview = provider.build_preview(req)

    if dry_run:
        output: dict[str, Any] = {
            "response": "[dry-run] Request prepared without calling external LLM.",
            "provider": provider.name,
            "model": model,
            "cached": False,
            "dry_run": True,
            "tokens_used": 0,
            "request_preview": preview,
        }
        for key in output_keys:
            output[key] = f"[dry-run:{key}]"
        return output

    cache_key = _DEFAULT_CACHE.build_key(
        provider=provider.name,
        model=model,
        system_prompt=system_prompt,
        prompt=prompt,
        output_keys=output_keys,
        temperature=temperature,
    )
    cached_payload = await _DEFAULT_CACHE.get(cache_key)
    if cached_payload is not None:
        return {**cached_payload, "cached": True, "dry_run": False}

    quota_scope = _user_quota_scope(credentials, provider.name)
    await _DEFAULT_QUOTA.consume(quota_scope, daily_limit=cfg.ai_daily_quota_per_user)

    if _INJECTED_HTTP_CLIENT is not None:
        llm_res = await provider.generate(
            req,
            api_key,
            http_client=_INJECTED_HTTP_CLIENT,
            timeout_sec=effective_timeout,
        )
    else:
        async with httpx.AsyncClient(
            timeout=effective_timeout,
            follow_redirects=False,
            transport=SSRFProtectedTransport(context="ai_connector"),
        ) as http_client:
            llm_res = await provider.generate(
                req,
                api_key,
                http_client=http_client,
                timeout_sec=effective_timeout,
            )

    result: dict[str, Any] = {
        "response": llm_res.text,
        "provider": llm_res.provider,
        "model": llm_res.model,
        "cached": False,
        "dry_run": False,
        "tokens_used": llm_res.tokens_used,
        "request_preview": preview,
    }
    for key, val in llm_res.structured.items():
        result[key] = val

    await _DEFAULT_CACHE.set(cache_key, result)
    return result


class AIGenerateReaction(BaseReaction):
    """Autonomous LLM generation node supporting Gemini, Claude, OpenAI, and OpenAI-compatible APIs."""

    name = "generate"
    description = "Generate text or structured JSON fields using an LLM (real or offline deterministic mode)."
    output_keys = frozenset({"response", "provider", "model", "cached", "dry_run", "tokens_used", "request_preview"})
    required_params = frozenset({"prompt"})
    sample_output = {
        "response": "Build #42 failed due to a missing dependency in backend tests.",
        "provider": "deterministic",
        "model": "deterministic-v1",
        "cached": False,
        "dry_run": True,
        "tokens_used": 24,
        "request_preview": {"provider": "deterministic", "endpoint": "offline://deterministic"},
    }

    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        return await _run_llm_request(
            credentials=credentials,
            prompt=str(config.get("prompt") or ""),
            system_prompt=str(config.get("system_prompt") or ""),
            model_override=str(config["model"]).strip() if config.get("model") else None,
            max_tokens_raw=config.get("max_tokens"),
            temperature_raw=config.get("temperature"),
            output_keys=_normalize_output_keys(config.get("output_keys")),
            dry_run=bool(config.get("dry_run", False)),
            timeout_sec=timeout_sec,
        )


class AIClassifyReaction(BaseReaction):
    """Classify an input text into one of a user-provided list of categories."""

    name = "classify"
    description = "Classify input text into one of the provided categories (real or offline deterministic mode)."
    output_keys = frozenset({"category", "reason", "response", "provider", "model", "cached", "dry_run"})
    required_params = frozenset({"text", "categories"})
    sample_output = {
        "category": "incident",
        "reason": "Detected failure keywords in input text.",
        "response": '{"category": "incident", "reason": "Detected failure keywords."}',
        "provider": "deterministic",
        "model": "deterministic-v1",
        "cached": False,
        "dry_run": True,
    }

    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        raw_cats = config.get("categories")
        if isinstance(raw_cats, str):
            categories = [c.strip() for c in raw_cats.split(",") if c.strip()]
        elif isinstance(raw_cats, list):
            categories = [str(c).strip() for c in raw_cats if str(c).strip()]
        else:
            categories = []

        cats_str = ", ".join(categories) if categories else "info, incident"
        sys_prompt = (
            f"Classify the user text into exactly one of these categories: [{cats_str}]. Explain briefly in 'reason'."
        )
        res = await _run_llm_request(
            credentials=credentials,
            prompt=str(config.get("text") or ""),
            system_prompt=sys_prompt,
            model_override=str(config["model"]).strip() if config.get("model") else None,
            max_tokens_raw=config.get("max_tokens", 128),
            temperature_raw=0.0,
            output_keys=("category", "reason"),
            dry_run=bool(config.get("dry_run", False)),
            timeout_sec=timeout_sec,
        )
        if categories and res.get("category") not in categories:
            res["category"] = categories[0]
        return res


class AIService(BaseService):
    """In-process AI-NODE service supporting Gemini, Claude, OpenAI, and OpenAI-compatible APIs."""

    name = "ai"
    display_name = "AI (LLM)"
    auth_type = "api_key"
    execution_mode = "internal"
    triggers = ()
    reactions = (AIGenerateReaction(), AIClassifyReaction())


def register(registry: ServiceRegistry) -> None:
    """Register the AI service into the central ServiceRegistry (auto-discovered at startup)."""
    registry.register(AIService())
