import hashlib
from typing import Any

import httpx

from src.ai.agent import resolve_bound_tools, run_ai_agent
from src.ai.cache import AICache
from src.ai.config import AISettings, get_ai_settings
from src.ai.errors import AICredentialError, AIInputTooLargeError
from src.ai.guard import AIGuard
from src.ai.memory import AIMemoryStore
from src.ai.provider import LLMRequest, default_model_for, resolve_provider
from src.ai.quota import AIQuotaTracker
from src.engine.registry import BaseReaction, BaseService, ServiceRegistry

_DEFAULT_CACHE = AICache()
_DEFAULT_QUOTA = AIQuotaTracker()
_DEFAULT_MEMORY = AIMemoryStore()
_INJECTED_HTTP_CLIENT: httpx.AsyncClient | None = None


def configure_ai_runtime(
    *,
    cache: AICache | None = None,
    quota: AIQuotaTracker | None = None,
    memory: AIMemoryStore | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> None:
    """Allow dependency injection of cache, quota, memory store, and AsyncClient."""
    global _DEFAULT_CACHE, _DEFAULT_QUOTA, _DEFAULT_MEMORY, _INJECTED_HTTP_CLIENT
    if cache is not None:
        _DEFAULT_CACHE = cache
    if quota is not None:
        _DEFAULT_QUOTA = quota
    if memory is not None:
        _DEFAULT_MEMORY = memory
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

    guard = AIGuard(
        enabled=cfg.ai_guard_enabled,
        mode=cfg.ai_guard_mode,
        pii_masking=cfg.ai_guard_pii_masking,
    )
    protected = guard.protect_request(prompt=prompt, system_prompt=system_prompt)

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
        prompt=protected.prompt,
        system_prompt=protected.system_prompt,
        max_tokens=bounded_tokens,
        temperature=temperature,
        output_keys=output_keys,
        base_url=base_url,
    )
    preview = provider.build_preview(req)
    preview["guard"] = protected.to_metadata()

    if dry_run:
        output: dict[str, Any] = {
            "response": "[dry-run] Request prepared without calling external LLM.",
            "provider": provider.name,
            "model": model,
            "cached": False,
            "dry_run": True,
            "tokens_used": 0,
            "request_preview": preview,
            "guard_flagged": protected.report.flagged,
            "guard_pii_masked": protected.pii_masked,
        }
        for key in output_keys:
            output[key] = f"[dry-run:{key}]"
        return output

    cache_key = _DEFAULT_CACHE.build_key(
        provider=provider.name,
        model=model,
        system_prompt=protected.system_prompt,
        prompt=protected.prompt,
        output_keys=output_keys,
        temperature=temperature,
    )
    cached_payload = await _DEFAULT_CACHE.get(cache_key)
    if cached_payload is not None:
        cached_result = {**cached_payload, "cached": True, "dry_run": False}
        return AIGuard.restore_output(
            cached_result,
            protected,
            restore_pii=cfg.ai_guard_restore_pii_in_output,
        )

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
        async with httpx.AsyncClient(timeout=effective_timeout) as http_client:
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

    # Store masked result in cache so Redis never holds plaintext PII.
    await _DEFAULT_CACHE.set(cache_key, result)
    return AIGuard.restore_output(
        result,
        protected,
        restore_pii=cfg.ai_guard_restore_pii_in_output,
    )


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


class AIAgentReaction(BaseReaction):
    """n8n-style AI Agent node with pluggable tools, optional Redis memory, and AIGuard protection."""

    name = "agent"
    description = (
        "Autonomous AI Agent capable of calling connected AREA tools (PostgreSQL read-only, GitHub, "
        "Discord, Jenkins, etc.) with optional conversation memory and AIGuard protection."
    )
    output_keys = frozenset(
        {
            "response",
            "provider",
            "model",
            "cached",
            "dry_run",
            "tokens_used",
            "iterations",
            "tool_calls",
            "memory_enabled",
            "memory_session_id",
            "guard_flagged",
            "guard_pii_masked",
            "request_preview",
        }
    )
    required_params = frozenset({"prompt"})
    sample_output = {
        "response": "Checked PostgreSQL and summarized 3 failing builds.",
        "provider": "deterministic",
        "model": "deterministic-v1",
        "cached": False,
        "dry_run": True,
        "tokens_used": 32,
        "iterations": 2,
        "tool_calls": [
            {
                "tool": "database_query_readonly",
                "service": "database",
                "reaction": "query_readonly",
                "status": "ok",
                "duration_ms": 12,
                "arguments": {"query": "SELECT 1 AS status LIMIT 10"},
                "result_preview": '{"columns": ["status"], "rows": [{"status": 1}], "row_count": 1}',
            }
        ],
        "memory_enabled": False,
        "memory_session_id": "",
        "guard_flagged": False,
        "guard_pii_masked": False,
        "request_preview": {"provider": "deterministic", "tools": ["database_query_readonly"]},
    }

    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        cfg = get_ai_settings()
        prompt = str(config.get("prompt") or "")
        system_prompt = str(config.get("system_prompt") or "")
        total_input_len = len(prompt) + len(system_prompt)
        if total_input_len > cfg.ai_max_input_chars:
            raise AIInputTooLargeError(total_input_len, cfg.ai_max_input_chars)

        provider_name, api_key, base_url, cred_model = _resolve_user_credentials(credentials, cfg)
        provider = resolve_provider(provider_name, cfg)
        model_override = str(config["model"]).strip() if config.get("model") else None
        model = (model_override or cred_model or default_model_for(provider_name, cfg)).strip()

        requested_tokens = (
            int(config["max_tokens"]) if config.get("max_tokens") is not None else cfg.ai_max_output_tokens
        )
        bounded_tokens = max(1, min(requested_tokens, cfg.ai_max_output_tokens))
        temperature = float(config["temperature"]) if config.get("temperature") is not None else 0.0
        effective_timeout = min(timeout_sec, cfg.ai_timeout_sec) if timeout_sec is not None else cfg.ai_timeout_sec
        max_iterations = (
            int(config["max_iterations"]) if config.get("max_iterations") is not None else cfg.ai_agent_max_iterations
        )

        tools = resolve_bound_tools(config.get("tools"))
        output_keys = _normalize_output_keys(config.get("output_keys"))
        dry_run = bool(config.get("dry_run", False))
        memory_enabled = bool(config.get("memory_enabled", False))
        memory_session_id = str(
            config.get("memory_session_id") or config.get("memory_session_key") or "default"
        ).strip()
        memory_max_messages = (
            int(config["memory_window"])
            if config.get("memory_window") is not None
            else cfg.ai_agent_memory_max_messages
        )
        quota_scope = _user_quota_scope(credentials, provider.name)

        if not dry_run:
            await _DEFAULT_QUOTA.consume(quota_scope, daily_limit=cfg.ai_daily_quota_per_user)

        async def _invoke(http_client: httpx.AsyncClient) -> dict[str, Any]:
            return await run_ai_agent(
                provider=provider,
                api_key=api_key,
                model=model,
                base_url=base_url,
                prompt=prompt,
                system_prompt=system_prompt,
                tools=tools,
                output_keys=output_keys,
                max_tokens=bounded_tokens,
                temperature=temperature,
                max_iterations=max_iterations,
                dry_run=dry_run,
                timeout_sec=effective_timeout,
                memory_store=_DEFAULT_MEMORY,
                memory_enabled=memory_enabled,
                memory_user_scope=quota_scope,
                memory_session_id=memory_session_id,
                memory_max_messages=memory_max_messages,
                http_client=http_client,
                settings=cfg,
            )

        if _INJECTED_HTTP_CLIENT is not None:
            return await _invoke(_INJECTED_HTTP_CLIENT)
        async with httpx.AsyncClient(timeout=effective_timeout) as http_client:
            return await _invoke(http_client)


class AIService(BaseService):
    """In-process AI-NODE service supporting Gemini, Claude, OpenAI, and OpenAI-compatible APIs."""

    name = "ai"
    display_name = "AI (LLM)"
    auth_type = "api_key"
    execution_mode = "internal"
    triggers = ()
    reactions = (AIGenerateReaction(), AIClassifyReaction(), AIAgentReaction())


def register(registry: ServiceRegistry) -> None:
    """Register the AI service into the central ServiceRegistry (auto-discovered at startup)."""
    registry.register(AIService())
