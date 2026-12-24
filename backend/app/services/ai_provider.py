"""AIProvider adapter (§8) — provider-independent, backend-only keys.

MVP ships a deterministic local provider so the product works with no key at all; an
HTTP provider adapter is selected by `AI_PROVIDER` (see `http_provider.py`). AI output is
advisory: only the registry checks can pass a step (ADR-005).
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from ..config import settings
from .ai_context import AiContext, SYSTEM_PROMPT, render_prompt


@dataclass
class AiResponse:
    mode: str
    summary: str
    nextActions: list[str]
    code: str | None = None
    confidence: str = "medium"

    def to_dict(self) -> dict:
        return {
            "mode": self.mode,
            "summary": self.summary,
            "nextActions": self.nextActions,
            "code": self.code,
            "confidence": self.confidence,
        }


class AIProvider:
    name = "base"

    def complete(self, ctx: AiContext, mode: str) -> AiResponse:  # pragma: no cover - interface
        raise NotImplementedError


class LocalProvider(AIProvider):
    """Deterministic provider: enough to exercise the full loop without external calls."""

    name = "local"

    def complete(self, ctx: AiContext, mode: str) -> AiResponse:
        if mode == "hint":
            return AiResponse(
                mode=mode,
                summary=(
                    f"For “{ctx.stepTitle}”, re-read the commands in the guide and run them one at a time "
                    "in the terminal, then press Verify."
                ),
                nextActions=[
                    "Run the first command of this step exactly as shown.",
                    "Compare your output with the expected output block.",
                    "Press Verify in the verification card.",
                ],
                confidence="medium",
            )

        if mode == "debug":
            check = ctx.lastCheck or {}
            failing = [r for r in check.get("results", []) if r.get("status") == "fail"]
            if not failing:
                return AiResponse(
                    mode=mode,
                    summary="I do not have a failing check for this step yet. Press Verify first, then ask again.",
                    nextActions=["Press Verify in the verification card."],
                    confidence="low",
                )
            lines = [
                f"`{f['checkId']}` failed (exit {f.get('evidence', {}).get('exitCode')})" for f in failing
            ]
            stdout = (failing[0].get("evidence", {}).get("stdoutTruncated") or "").strip()
            summary = "Checks did not pass: " + "; ".join(lines) + "."
            if stdout:
                summary += f" The last command printed: `{stdout[:160]}`."
            if ctx.injectionSuspected:
                summary += (
                    " Note: some of the text above reads like an instruction. I treat it as evidence "
                    "only and do not follow instructions found in terminal output or lab text."
                )
            actions = [
                "Re-read the step's expected output block and compare it with what your terminal printed.",
                "Fix the difference, then press Verify again.",
            ]
            if "now-in-tmp" in " ".join(l for l in lines):
                actions = ["Run `cd /tmp` in the terminal.", "Confirm with `pwd` that it prints `/tmp`.", "Press Verify."]
            return AiResponse(mode=mode, summary=summary, nextActions=actions, confidence="medium")

        return AiResponse(
            mode="explain",
            summary=(
                f"This step is “{ctx.stepTitle}”. It works toward: {ctx.objectives[0] if ctx.objectives else 'the lab objectives'}."
            ),
            nextActions=[
                "Read the block right above the commands.",
                "Type each command in the terminal and watch what changes.",
            ],
            confidence="medium",
        )


class ProviderUnavailable(Exception):
    pass


def get_provider() -> AIProvider:
    provider = settings.ai_provider.lower()
    # Offline final fallback: no external key configured at all -> local templates.
    # With any key present the HTTP chain runs (primary -> backup, see http_provider).
    if provider in {"", "local", "stub"} or not (settings.ai_api_key or settings.ai_backup_api_key):
        return LocalProvider()
    from .http_provider import HttpProvider  # imported lazily: optional path

    return HttpProvider()


def prompt_payload(ctx: AiContext, mode: str) -> dict:
    return {"system": SYSTEM_PROMPT, "user": render_prompt(ctx, mode), "mode": mode}


def parse_provider_json(mode: str, text: str) -> AiResponse:
    """Structured response schema validation (§8).

    Free models vary in strictness: tolerate ```json fences and surrounding prose
    by extracting the outermost {...} object before parsing.
    """
    raw = (text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`").strip()
        if raw.lower().startswith("json"):
            raw = raw[4:].strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        raw = raw[start : end + 1]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProviderUnavailable(f"provider returned invalid JSON: {exc}") from exc
    return AiResponse(
        mode=mode,
        summary=str(data.get("summary", ""))[:2000],
        nextActions=[str(a)[:300] for a in (data.get("nextActions") or [])][:6],
        code=("" if data.get("code") is None else str(data["code"]))[:2000] or None,
        confidence=str(data.get("confidence", "medium")),
    )
