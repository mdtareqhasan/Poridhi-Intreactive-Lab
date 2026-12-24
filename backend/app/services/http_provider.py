"""HTTP provider adapter with backup fallback (§8).

Primary config (``AI_*``) is tried first, then the backup config (``AI_BACKUP_*``);
both are OpenAI-compatible chat-completions endpoints selected purely by env, so
switching vendor needs no code change. When no key is configured at all,
``get_provider`` returns the deterministic local provider instead — that is the
offline final fallback.

Defaults wired in config: primary = Gemini free tier (AI Studio key), backup =
Groq free tier. A provider that rejects ``response_format: json_object`` is
retried once without it, and the reply JSON is extracted tolerantly (fences /
surrounding text), because free models vary in strictness.
"""

from __future__ import annotations

import httpx

from ..config import settings
from .ai_context import AiContext, SYSTEM_PROMPT, render_prompt
from .ai_provider import AIProvider, AiResponse, ProviderUnavailable, parse_provider_json


def _entries() -> list[tuple[str, str, str, str]]:
    """(label, url, model, api_key) for every fully-configured provider, primary first."""
    out = []
    primary = ("primary", settings.ai_base_url, settings.ai_model, settings.ai_api_key)
    backup = ("backup", settings.ai_backup_base_url, settings.ai_backup_model, settings.ai_backup_api_key)
    for label, url, model, key in (primary, backup):
        if url and model and key:
            out.append((label, url, model, key))
    return out


def _explain(exc: Exception, label: str) -> str:
    """Turn an HTTP failure into something a deployer can act on.

    The raw `Client error '400 Bad Request' for url '...'` line hides the provider's own
    message, which is the only thing that says *why* (bad key vs unknown model vs bad
    body). Include the response body, and name the env vars to fix.
    """
    response = getattr(exc, "response", None)
    if response is None:
        return str(exc)
    status = getattr(response, "status_code", 0)
    detail = ""
    try:
        detail = response.text
    except Exception:
        detail = ""
    detail = " ".join(detail.split())[:300]
    hint = {
        400: f"check {label} AI_MODEL/AI_BASE_URL",
        401: f"the {label} API key was rejected — check AI_API_KEY/AI_BACKUP_API_KEY",
        403: f"the {label} key has no access — check AI_API_KEY/AI_BACKUP_API_KEY",
        404: f"{label} endpoint or model does not exist — check AI_MODEL/AI_BASE_URL",
        429: f"{label} rate limit or quota exceeded — retry later",
    }.get(status, "")
    suffix = f" ({hint})" if hint else ""
    return f"HTTP {status}{suffix}: {detail}" if detail else f"HTTP {status}{suffix}"


class HttpProvider(AIProvider):
    name = "http"

    def complete(self, ctx: AiContext, mode: str) -> AiResponse:
        entries = _entries()
        if not entries:
            raise ProviderUnavailable("no AI provider configured (set AI_API_KEY and/or AI_BACKUP_API_KEY)")
        errors: list[str] = []
        for label, url, model, key in entries:
            try:
                return self._call(url, model, key, ctx, mode, json_mode=True)
            except Exception as exc:
                errors.append(f"{label}: {_explain(exc, label)}")
            # Some providers/models reject response_format — retry plain before giving up on this entry.
            try:
                return self._call(url, model, key, ctx, mode, json_mode=False)
            except Exception as exc:
                errors.append(f"{label} (no-json-mode): {_explain(exc, label)}")
        raise ProviderUnavailable("all AI providers failed: " + "; ".join(errors))

    def _call(self, url: str, model: str, key: str, ctx: AiContext, mode: str, *, json_mode: bool) -> AiResponse:
        payload: dict = {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": render_prompt(ctx, mode)},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {key}"},
            )
        resp.raise_for_status()
        data = resp.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailable(f"unexpected provider response: {str(data)[:300]}") from exc
        return parse_provider_json(mode, text)
