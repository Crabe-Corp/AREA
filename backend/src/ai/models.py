import httpx

from src.ai.config import AISettings, get_ai_settings
from src.ai.errors import AICredentialError, AIProviderError
from src.ai.provider import validate_provider_base_url


def _format_item(model_id: str, display_name: str | None = None) -> dict[str, str]:
    clean_id = model_id.strip()
    return {
        "id": clean_id,
        "display_name": (display_name or clean_id).strip() or clean_id,
    }


def _raise_for_status(resp: httpx.Response, provider: str) -> None:
    if resp.status_code < 400:
        return
    if resp.status_code in {401, 403}:
        raise AICredentialError(f"AI provider '{provider}' rejected the API key ({resp.status_code}).")
    raise AIProviderError(
        f"AI provider '{provider}' returned HTTP {resp.status_code} while listing models.",
        status_code=502 if resp.status_code >= 500 else resp.status_code,
    )


async def list_provider_models(
    *,
    provider: str,
    api_key: str,
    base_url: str | None = None,
    settings: AISettings | None = None,
    http_client: httpx.AsyncClient | None = None,
    timeout_sec: float = 10.0,
) -> list[dict[str, str]]:
    """Fetch live available model IDs from the user's LLM provider API (never logs or leaks API keys)."""
    cfg = settings or get_ai_settings()
    normalized = provider.strip().lower()
    key = api_key.strip()

    if normalized == "deterministic":
        return [_format_item("deterministic-v1", "Deterministic Offline v1")]

    if not key:
        raise AICredentialError("An API key is required to list models.", status_code=422)

    async def _do_fetch(client: httpx.AsyncClient) -> list[dict[str, str]]:
        if normalized == "gemini":
            base = (
                validate_provider_base_url(base_url)
                if base_url and base_url.strip()
                else cfg.ai_default_gemini_base_url.rstrip("/")
            )
            models: list[dict[str, str]] = []
            page_token: str | None = None
            for _ in range(3):
                params: dict[str, str] = {"pageSize": "100"}
                if page_token:
                    params["pageToken"] = page_token
                resp = await client.get(
                    f"{base}/models",
                    headers={"x-goog-api-key": key},
                    params=params,
                    timeout=timeout_sec,
                )
                _raise_for_status(resp, "gemini")
                data = resp.json()
                for entry in data.get("models") or []:
                    if not isinstance(entry, dict):
                        continue
                    methods = entry.get("supportedGenerationMethods")
                    if isinstance(methods, list) and "generateContent" not in methods:
                        continue
                    raw_name = str(entry.get("name") or "")
                    model_id = raw_name.removeprefix("models/")
                    if model_id:
                        models.append(_format_item(model_id, str(entry.get("displayName") or model_id)))
                next_tok = data.get("nextPageToken")
                if not next_tok:
                    break
                page_token = str(next_tok)
            return sorted(models, key=lambda m: m["id"], reverse=True)

        if normalized in {"anthropic", "claude"}:
            base = (
                validate_provider_base_url(base_url)
                if base_url and base_url.strip()
                else cfg.ai_default_anthropic_base_url.rstrip("/")
            )
            resp = await client.get(
                f"{base}/models",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                params={"limit": "100"},
                timeout=timeout_sec,
            )
            _raise_for_status(resp, "anthropic")
            data = resp.json()
            models = [
                _format_item(str(e.get("id") or ""), str(e.get("display_name") or e.get("id") or ""))
                for e in (data.get("data") or [])
                if isinstance(e, dict) and e.get("id")
            ]
            return sorted(models, key=lambda m: m["id"], reverse=True)

        if normalized in {"openai", "chatgpt", "openai_compatible"}:
            base = (
                validate_provider_base_url(base_url)
                if base_url and base_url.strip()
                else cfg.ai_default_openai_base_url.rstrip("/")
            )
            resp = await client.get(
                f"{base}/models",
                headers={"Authorization": f"Bearer {key}"},
                timeout=timeout_sec,
            )
            _raise_for_status(resp, normalized)
            data = resp.json()
            models = [
                _format_item(str(e.get("id") or ""))
                for e in (data.get("data") or [])
                if isinstance(e, dict) and e.get("id")
            ]
            return sorted(models, key=lambda m: m["id"])

        raise AICredentialError(f"Unsupported AI provider '{provider}'.", status_code=422)

    if http_client is not None:
        return await _do_fetch(http_client)
    async with httpx.AsyncClient(timeout=timeout_sec) as client:
        return await _do_fetch(client)
