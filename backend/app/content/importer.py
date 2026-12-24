"""README → lab.yaml importer (§20.3). Offline/CI tool, never runs at request time."""

from __future__ import annotations

import re
from typing import Any

TITLE = re.compile(r"^#\s+(?P<title>.+)$")
META = re.compile(r"^>\s*(?P<key>Module|Lab|Level|Duration)\s*:\s*(?P<value>.+)$", re.I)
STEP = re.compile(r"^##\s+(?P<title>Step\s+\d+\s*:?.+)$")
OBJECTIVES = re.compile(r"^##\s+Objectives\s*$", re.I)
CONCLUSION = re.compile(r"^##\s+Conclusion\s*$", re.I)
FENCE = re.compile(r"^```(?P<lang>[\w+-]*)")
IMAGE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<path>[^)]+)\)")
BULLET = re.compile(r"^[-*]\s+(?P<text>.+)$")
NUMBERED = re.compile(r"^\d+\.\s+")
TABLE_ROW = re.compile(r"^\|")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "step"


def import_readme(md_text: str, *, lab_id: str, category: str) -> dict[str, Any]:
    """Best-effort mapping of an S3-style README into a lab.yaml dict.

    `checks:` is deliberately left empty with a TODO comment — CI must fail publish until
    an author wires registered check ids (§20.3).
    """
    lines = md_text.splitlines()
    title = lab_id
    meta: dict[str, str] = {}
    objectives: list[str] = []
    steps: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    buffer: list[str] = []
    in_objectives = False
    i = 0

    def flush_paragraph() -> None:
        nonlocal buffer
        text = "\n".join(l for l in buffer).strip()
        buffer = []
        if not text or current is None:
            return
        if text.startswith(">"):
            current["blocks"].append(
                {"type": "callout", "variant": "warning", "text": text.lstrip("> ").strip()}
            )
        else:
            current["blocks"].append({"type": "text", "md": text})

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        m = TITLE.match(stripped)
        if m and i == 0:
            title = m.group("title").strip()
            i += 1
            continue

        m = META.match(stripped)
        if m:
            meta[m.group("key").lower()] = m.group("value").strip()
            i += 1
            continue

        if OBJECTIVES.match(stripped):
            flush_paragraph()
            in_objectives = True
            i += 1
            continue

        if CONCLUSION.match(stripped):
            flush_paragraph()
            in_objectives = False
            current = {
                "id": f"step-{len(steps) + 1}-conclusion",
                "title": "Conclusion",
                "checks": [],
                "blocks": [],
            }
            steps.append(current)
            i += 1
            continue

        m = STEP.match(stripped)
        if m:
            flush_paragraph()
            in_objectives = False
            current = {
                "id": f"step-{len(steps) + 1}-{_slug(m.group('title'))}",
                "title": m.group("title").strip(),
                "checks": [],  # TODO(author): add registered check ids before publishing
                "blocks": [],
            }
            steps.append(current)
            i += 1
            continue

        if in_objectives:
            m = BULLET.match(stripped)
            if m:
                objectives.append(m.group("text").strip())
                i += 1
                continue
            if stripped and not stripped.startswith("#"):
                i += 1
                continue

        fence = FENCE.match(stripped)
        if fence and current is not None:
            flush_paragraph()
            lang = fence.group("lang") or "text"
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            code = "\n".join(body).rstrip()
            block_type = "command" if lang in {"bash", "sh", "shell"} else "code"
            current["blocks"].append({"type": block_type, "lang": lang, "code": code})
            continue

        m = IMAGE.match(stripped)
        if m and current is not None:
            flush_paragraph()
            current["blocks"].append(
                {"type": "diagram", "image": m.group("path"), "alt": m.group("alt") or "diagram"}
            )
            i += 1
            continue

        if TABLE_ROW.match(stripped) and current is not None:
            flush_paragraph()
            rows: list[list[str]] = []
            while i < len(lines) and TABLE_ROW.match(lines[i].strip()):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not set("".join(cells)) <= set("-: "):
                    rows.append(cells)
                i += 1
            if rows:
                current["blocks"].append({"type": "table", "header": rows[0], "rows": rows[1:]})
            continue

        m = BULLET.match(stripped)
        if m and current is not None and not in_objectives:
            flush_paragraph()
            items: list[str] = []
            while i < len(lines):
                b = BULLET.match(lines[i].strip())
                n = NUMBERED.match(lines[i].strip())
                if b:
                    items.append(b.group("text").strip())
                elif n:
                    items.append(lines[i].strip()[n.end() :].strip())
                elif lines[i].strip():
                    break
                i += 1
                if i < len(lines) and not lines[i].strip():
                    break
            current["blocks"].append({"type": "list", "items": items})
            continue

        if current is not None:
            if stripped:
                buffer.append(line)
            else:
                flush_paragraph()
            i += 1
            continue

        i += 1

    flush_paragraph()

    return {
        "specVersion": 1,
        "lab": {
            "id": lab_id,
            "title": title,
            "category": category,
            "module": _slug(meta.get("module", f"{category}-basics")),
            "level": meta.get("level", "beginner").lower(),
            "durationMin": int(re.sub(r"\D", "", meta.get("duration", "60")) or 60),
            "environment": {"profile": "linux-basic"},
            "objectives": objectives or ["Complete the lab steps"],
        },
        "steps": steps,
    }
