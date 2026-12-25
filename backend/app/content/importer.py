"""README -> lab.yaml importer (§20.3). Offline/CI tool, never runs at request time.

Parses a source README into a lab spec dict: every `##` heading becomes a step
(intro preamble becomes the Introduction step), `###`+ become heading blocks,
fences become command/code blocks, images become diagram blocks, tables/lists/
blockquotes map to their block types. `checks:` is left empty — an author wires
registered check ids in the admin panel before publishing (§20.3).
"""

from __future__ import annotations

import re
from typing import Any

TITLE = re.compile(r"^#\s+(?P<title>.+)$")
META = re.compile(r"(Module|Level|Duration)\s*[:：]\s*([^\n]+)", re.I)
OBJECTIVES = re.compile(r"^##\s+Objectives\s*$", re.I)
FENCE = re.compile(r"^```([\w+-]*)")
HEAD = re.compile(r"^(#{1,6})\s+(.+)$")
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
BULLET = re.compile(r"^[-*]\s+(?P<text>.+)$")
NUMBERED = re.compile(r"^\d+[.)]\s+(?P<text>.+)$")


def slugify(text: str, limit: int = 48) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:limit].strip("-") or "lab"


def _clean(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("`", "").replace("**", "").replace("__", "")
    return re.sub(r"\s+", " ", text).strip()[:160]


def import_readme(
    md_text: str,
    *,
    lab_id: str,
    category: str,
    module: str | None = None,
    profile: str = "linux-basic",
) -> dict[str, Any]:
    lines = md_text.splitlines()
    title = lab_id
    meta: dict[str, str] = {}
    objectives: list[str] = []
    steps: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    buffer: list[str] = []
    in_objectives = False
    seen_title = False

    def new_step(step_title: str) -> dict[str, Any]:
        s = {
            "id": f"step-{len(steps) + 1}-{slugify(step_title, 36)}",
            "title": step_title,
            "checks": [],
            "blocks": [],
        }
        steps.append(s)
        return s

    def emit_text(text: str) -> None:
        if current is None:
            return
        text = text.strip()
        if not text:
            return
        pos = 0
        for m in IMAGE.finditer(text):
            before = text[pos : m.start()].strip()
            if before:
                current["blocks"].append({"type": "text", "md": before})
            current["blocks"].append({"type": "diagram", "image": m.group(2), "alt": m.group(1) or "diagram"})
            pos = m.end()
        tail = text[pos:].strip()
        if tail:
            if tail.startswith(">"):
                current["blocks"].append(
                    {"type": "callout", "variant": "warning", "text": tail.lstrip("> ").strip()}
                )
            else:
                current["blocks"].append({"type": "text", "md": tail})

    def flush() -> None:
        nonlocal buffer
        if buffer:
            emit_text("\n".join(buffer))
            buffer = []

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        fence = FENCE.match(stripped)
        if fence:
            if current is None:
                current = new_step("Introduction")
            flush()
            lang = fence.group(1) or "text"
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            code = "\n".join(body).rstrip()
            if code:
                current["blocks"].append(
                    {"type": "command" if lang in {"bash", "sh", "shell", "console"} else "code",
                     "lang": lang, "code": code}
                )
            continue

        h = HEAD.match(stripped)
        if h and not stripped.startswith(">"):
            level, text = len(h.group(1)), h.group(2).strip()
            if level == 1 and not seen_title:
                title = text
                seen_title = True
                i += 1
                continue
            if level == 2:
                flush()
                in_objectives = bool(OBJECTIVES.match(stripped))
                if not in_objectives:
                    current = new_step(text)
                i += 1
                continue
            if level >= 3 and current is not None and not in_objectives:
                flush()
                current["blocks"].append({"type": "heading", "level": min(level, 4), "text": text})
                i += 1
                continue
            i += 1
            continue

        for key in ("Level", "Duration", "Module"):
            m = re.search(rf"{key}\s*[:：]\s*(.+)", stripped, re.I)
            if m and key.lower() not in meta and len(stripped) < 120:
                meta[key.lower()] = m.group(1).strip().strip("*").strip()

        if in_objectives:
            b = BULLET.match(stripped) or NUMBERED.match(stripped)
            if b:
                objectives.append(_clean(b.group("text")))
            i += 1
            continue

        if stripped.startswith("|") and current is not None:
            flush()
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not set("".join(cells)) <= set("-: "):
                    rows.append(cells)
                i += 1
            if len(rows) >= 2:
                width = max(len(r) for r in rows)
                rows = [r + [""] * (width - len(r)) for r in rows]
                current["blocks"].append({"type": "table", "header": rows[0], "rows": rows[1:]})
            continue

        b = BULLET.match(stripped) or NUMBERED.match(stripped)
        if b and current is not None:
            flush()
            items: list[str] = []
            while i < len(lines):
                ls = lines[i].strip()
                bb = BULLET.match(ls) or NUMBERED.match(ls)
                if bb:
                    items.append(bb.group("text").strip())
                    i += 1
                elif not ls:
                    i += 1
                    break
                else:
                    break
            if items:
                current["blocks"].append({"type": "list", "items": items})
            continue

        if stripped:
            if current is None and (seen_title or any(l.startswith("#") for l in lines[: i + 1])):
                current = new_step("Introduction")
            if current is not None:
                buffer.append(line)
        else:
            flush()
        i += 1

    flush()
    steps = [s for s in steps if s["blocks"]]

    level_raw = (meta.get("level") or "").lower()
    level = (
        "advanced" if ("advanced" in level_raw or "expert" in level_raw)
        else "intermediate" if "intermediate" in level_raw
        else "beginner"
    )
    try:
        duration = int(re.sub(r"\D", "", meta.get("duration", "") or "") or 60)
    except ValueError:
        duration = 60
    duration = max(10, min(duration, 480))
    objs = [o for o in dict.fromkeys(objectives) if o][:8] or [f"Understand and practice: {title}"]

    return {
        "specVersion": 1,
        "lab": {
            "id": lab_id,
            "title": title,
            # `category`/`module` are schema slugs, so a human label typed in the panel
            # ("Agent Security") has to become "agent-security" before validation.
            "category": slugify(category, 64),
            "module": slugify(module or meta.get("module") or f"{slugify(category, 64)}-basics", 48),
            "level": level,
            "durationMin": duration,
            "environment": {"profile": profile},
            "objectives": objs,
        },
        "steps": steps,
    }
