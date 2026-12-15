import asyncio
import json

import httpx
import pytest

from src.ai.cache import AICache
from src.ai.config import get_ai_settings
from src.ai.errors import AICredentialError, AIInputTooLargeError, AIQuotaExceededError
from src.ai.quota import AIQuotaTracker
from src.connectors.ai import AIGenerateReaction, configure_ai_runtime
from src.engine.registry import get_service_registry
from src.engine.validator import WorkflowValidationError, validate_workflow
from src.schemas.workflows import ReactionSpec, TriggerSpec, WorkflowCreateRequest


@pytest.fixture(autouse=True)
def _reset_ai_runtime(monkeypatch: pytest.MonkeyPatch):
    cache = AICache()
    quota = AIQuotaTracker()
    configure_ai_runtime(cache=cache, quota=quota, http_client=None)
    get_ai_settings.cache_clear()
    yield
    configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=None)
    get_ai_settings.cache_clear()


def test_ai_service_auto_discovered_in_registry() -> None:
    registry = get_service_registry()
    assert registry.get_plugin("ai") is not None
    defn = registry.get("ai")
    assert defn is not None
    assert defn.auth_type == "api_key"
    assert defn.execution_mode == "internal"
    assert "generate" in defn.reactions
    assert "classify" in defn.reactions


def test_deterministic_mode_is_100_percent_reproducible_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODE", "deterministic")
    get_ai_settings.cache_clear()

    # Transport that fails if any outbound HTTP call is attempted
    def fail_transport(_req: httpx.Request) -> httpx.Response:
        raise AssertionError("Deterministic mode must never perform outbound HTTP calls")

    async def _run() -> tuple[dict, dict]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(fail_transport)) as client:
            configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=client)
            reaction = AIGenerateReaction()
            cfg = {"prompt": "Jenkins build #42 failed with timeout error", "output_keys": ["summary", "severity"]}
            first = await reaction.execute(credentials={}, config=cfg)
            # Clear cache to prove deterministic output is identical even without cache
            configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=client)
            second = await reaction.execute(credentials={}, config=cfg)
            return first, second

    first, second = asyncio.run(_run())
    assert first["provider"] == "deterministic"
    assert first["severity"] == "high"
    assert first["summary"] == second["summary"]
    assert first["response"] == second["response"]


def test_real_providers_gemini_claude_openai_and_compatible(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODE", "real")
    get_ai_settings.cache_clear()
    seen_calls: list[tuple[str, str | None, str | None, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_calls.append(
            (
                str(request.url),
                request.headers.get("Authorization"),
                request.headers.get("x-goog-api-key"),
                request.headers.get("x-api-key"),
            )
        )
        url = str(request.url)
        if "generativelanguage.googleapis.com" in url:
            return httpx.Response(
                200,
                json={
                    "candidates": [{"content": {"parts": [{"text": '{"summary": "Gemini OK"}'}]}}],
                    "usageMetadata": {"totalTokenCount": 18},
                },
            )
        if "api.anthropic.com" in url:
            return httpx.Response(
                200,
                json={
                    "model": "claude-sonnet-4-5-20250929",
                    "content": [{"type": "text", "text": '{"summary": "Claude OK"}'}],
                    "usage": {"input_tokens": 10, "output_tokens": 7},
                },
            )
        return httpx.Response(
            200,
            json={
                "model": "gpt-4o-mini",
                "choices": [{"message": {"content": '{"summary": "OpenAI OK"}'}}],
                "usage": {"total_tokens": 22},
            },
        )

    async def _run() -> list[dict]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=client)
            reaction = AIGenerateReaction()
            out = []
            for creds in [
                {"provider": "gemini", "api_key": "AIza-user-key"},
                {"provider": "anthropic", "api_key": "sk-ant-user-key"},
                {"provider": "openai", "api_key": "sk-openai-user-key"},
                {
                    "provider": "openai_compatible",
                    "api_key": "gsk-groq-key",
                    "base_url": "https://api.groq.com/openai/v1",
                    "model": "llama-3.3-70b-versatile",
                },
            ]:
                out.append(
                    await reaction.execute(
                        credentials=creds,
                        config={"prompt": "Summarize build #1", "output_keys": ["summary"]},
                    )
                )
            return out

    results = asyncio.run(_run())
    assert results[0]["summary"] == "Gemini OK"
    assert results[1]["summary"] == "Claude OK"
    assert results[2]["summary"] == "OpenAI OK"
    assert results[3]["summary"] == "OpenAI OK"
    assert seen_calls[0][2] == "AIza-user-key"
    assert seen_calls[1][3] == "sk-ant-user-key"
    assert seen_calls[2][1] == "Bearer sk-openai-user-key"
    assert seen_calls[3][0] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen_calls[3][1] == "Bearer gsk-groq-key"


def test_cache_avoids_second_outbound_call(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODE", "real")
    get_ai_settings.cache_clear()
    call_count = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Cached answer"}}], "usage": {"total_tokens": 12}},
        )

    async def _run() -> tuple[dict, dict]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=client)
            reaction = AIGenerateReaction()
            creds = {"provider": "openai", "api_key": "sk-cache-test"}
            cfg = {"prompt": "Identical prompt"}
            first = await reaction.execute(credentials=creds, config=cfg)
            second = await reaction.execute(credentials=creds, config=cfg)
            return first, second

    first, second = asyncio.run(_run())
    assert call_count == 1
    assert first["cached"] is False
    assert second["cached"] is True
    assert second["response"] == "Cached answer"


def test_dry_run_exposes_sanitized_request_without_sending(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODE", "real")
    get_ai_settings.cache_clear()
    secret_key = "sk-ant-super-secret-do-not-leak"

    def fail_transport(_req: httpx.Request) -> httpx.Response:
        raise AssertionError("Dry-run must never send an outbound HTTP request")

    async def _run() -> dict:
        async with httpx.AsyncClient(transport=httpx.MockTransport(fail_transport)) as client:
            configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=client)
            reaction = AIGenerateReaction()
            return await reaction.execute(
                credentials={"provider": "anthropic", "api_key": secret_key},
                config={"prompt": "Analyze PR #56", "output_keys": ["summary"], "dry_run": True},
            )

    res = asyncio.run(_run())
    assert res["dry_run"] is True
    assert res["summary"] == "[dry-run:summary]"
    assert res["request_preview"]["endpoint"] == "https://api.anthropic.com/v1/messages"
    assert secret_key not in json.dumps(res)


def test_cost_bounds_size_limit_quota_and_missing_user_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("AI_MAX_INPUT_CHARS", "50")
    monkeypatch.setenv("AI_DAILY_QUOTA_PER_USER", "1")
    get_ai_settings.cache_clear()

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    async def _run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            configure_ai_runtime(cache=AICache(), quota=AIQuotaTracker(), http_client=client)
            reaction = AIGenerateReaction()

            with pytest.raises(AICredentialError):
                await reaction.execute(credentials={"provider": "openai"}, config={"prompt": "hi"})

            with pytest.raises(AIInputTooLargeError):
                await reaction.execute(
                    credentials={"provider": "openai", "api_key": "sk-1"},
                    config={"prompt": "x" * 60},
                )

            creds = {"provider": "openai", "api_key": "sk-1", "_user_id": "user-42"}
            await reaction.execute(credentials=creds, config={"prompt": "call 1"})
            with pytest.raises(AIQuotaExceededError):
                await reaction.execute(credentials=creds, config={"prompt": "call 2"})

    asyncio.run(_run())


def test_per_instance_output_keys_validated_on_save() -> None:
    valid_wf = WorkflowCreateRequest(
        name="AI Incident Summary",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="ai_step",
                service="ai",
                reaction="generate",
                config={
                    "prompt": "Summarize PR {{ trigger.title }}",
                    "output_keys": ["summary", "severity"],
                },
            ),
            ReactionSpec(
                id="notify",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "[{{ ai_step.severity }}] {{ ai_step.summary }}",
                },
            ),
        ],
    )
    validate_workflow(valid_wf)

    invalid_wf = WorkflowCreateRequest(
        name="AI Invalid Reference",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="ai_step",
                service="ai",
                reaction="generate",
                config={
                    "prompt": "Summarize PR {{ trigger.title }}",
                    "output_keys": ["summary"],
                },
            ),
            ReactionSpec(
                id="notify",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "{{ ai_step.nonexistent_key }}",
                },
            ),
        ],
    )
    with pytest.raises(WorkflowValidationError):
        validate_workflow(invalid_wf)
