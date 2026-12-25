#!/usr/bin/env python3
"""Rebuild kept labs' step blocks in ORIGINAL README order (images + diagrams).

Why: the per-step diagram generator appended every original screenshot to the
end of its step, so in the guide screenshots no longer sit where the source
documentation puts them. This script re-parses each source README (same rules
as the importer: every `##` is a step, inline images split paragraphs), then:

  * local screenshot/SVG refs -> `image` blocks (images/original/) placed at
    their exact README position between the surrounding text/code blocks;
  * AWS animated refs (`images/animated/*.svg`) -> `diagram` blocks, also at
    their README position (AWS diagrams themselves are never regenerated);
  * docker/linux generated step diagrams -> inserted by concept: after the
    step's intro text, immediately before its first command/code block;
  * the author meta-note callout ("Animated diagrams: ... images/animated/")
    is dropped (it is not student content);
  * external refs whose basename exists in the source `images/` folder are
    embedded from that local copy; purely external refs are dropped.

Run:  python scripts/resequence_lab_images.py [--dry-run]
Only the kept demo labs are touched (Linux image 01-09, Docker basics+compose,
AWS EKS). Docs sources are read-only. MVP/Kubernetes labs are not touched.
"""
from __future__ import annotations

import pathlib
import re
import shutil
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.content.loader import load_spec  # noqa: E402
from app.routers.content import validate_lab_dir  # noqa: E402

IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
FENCE_RE = re.compile(r"^```([\w+-]*)")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.+)$")
BULLET_RE = re.compile(r"^[-*]\s+(.+)$")
NUMBERED_RE = re.compile(r"^\d+[.)]\s+(.+)$")


def slug(text: str, limit: int = 36) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:limit].strip("-") or "step"


def clean_md(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("`", "").replace("**", "").replace("__", "")
    return re.sub(r"\s+", " ", text).strip()[:160]


def parse_blocks(md_text: str):
    """README -> (title, objectives, steps) preserving original element order."""
    lines = md_text.splitlines()
    title = ""
    objectives: list[str] = []
    steps: list[dict] = []
    current: dict | None = None
    buffer: list[str] = []
    in_objectives = False
    seen_title = False

    def new_step(step_title: str) -> dict:
        s = {"id": f"step-{len(steps) + 1}-{slug(step_title)}", "title": step_title, "checks": [], "blocks": []}
        steps.append(s)
        return s

    def emit_text(text: str) -> None:
        if current is None:
            return
        text = text.strip()
        if not text:
            return
        pos = 0
        for m in IMG_RE.finditer(text):
            before = text[pos : m.start()].strip()
            if before:
                current["blocks"].append({"type": "text", "md": before})
            current["blocks"].append({"type": "diagram", "image": m.group(2), "alt": m.group(1) or "diagram"})
            pos = m.end()
        tail = text[pos:].strip()
        if tail:
            if tail.startswith(">"):
                current["blocks"].append({"type": "callout", "variant": "warning", "text": tail.lstrip("> ").strip()})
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
        fence = FENCE_RE.match(stripped)
        if fence and current is not None:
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
                    {"type": "command" if lang in {"bash", "sh", "shell", "console"} else "code", "lang": lang, "code": code}
                )
            continue
        if fence:
            if current is None:
                current = new_step("Introduction")
            continue

        h = HEAD_RE.match(stripped)
        if h and not stripped.startswith(">"):
            level, text = len(h.group(1)), h.group(2).strip()
            if level == 1 and not seen_title:
                title = text
                seen_title = True
                i += 1
                continue
            if level == 2:
                flush()
                in_objectives = text.lower().startswith("objective")
                if not in_objectives:
                    current = new_step(text)
                i += 1
                continue
            if level >= 3 and current is not None and not in_objectives:
                # H4/H5/H6 were previously dropped entirely — keep them as headings.
                flush()
                current["blocks"].append({"type": "heading", "level": min(level, 4), "text": text})
                i += 1
                continue
            i += 1
            continue

        if in_objectives:
            b = BULLET_RE.match(stripped) or NUMBERED_RE.match(stripped)
            if b:
                objectives.append(clean_md(b.group(1)))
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

        b = BULLET_RE.match(stripped) or NUMBERED_RE.match(stripped)
        if b and current is not None:
            flush()
            items: list[str] = []
            while i < len(lines):
                ls = lines[i].strip()
                bb = BULLET_RE.match(ls) or NUMBERED_RE.match(ls)
                if bb:
                    items.append(bb.group(1).strip())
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
    return title, objectives, [s for s in steps if s["blocks"]]


def source_readme(raw: str, title: str) -> pathlib.Path | None:
    m = re.search(r"Imported from docs/(.+?)/README\.md", raw)
    if m:
        p = ROOT / "docs" / m.group(1) / "README.md"
        if p.exists():
            return p
    for base in ("Linux Labs", "Docker Labs", "AWS EKS Labs"):
        for readme in (ROOT / "docs" / base).rglob("README.md"):
            for line in readme.read_text(encoding="utf-8", errors="ignore").splitlines()[:5]:
                if line.startswith("#") and re.sub(r"[^a-z0-9]+", " ", line.lstrip("# ").lower()).strip() == \
                        re.sub(r"[^a-z0-9]+", " ", title.lower()).strip():
                    return readme
    return None


def is_meta_note(block: dict) -> bool:
    txt = str(block.get("text") or block.get("md") or "")
    return "Animated diagrams:" in txt and "images/animated/" in txt


def rebuild(lab_dir: pathlib.Path, category: str, dry_run: bool) -> dict:
    raw = (lab_dir / "lab.yaml").read_text(encoding="utf-8")
    header = "\n".join(l for l in raw.splitlines() if l.startswith("#"))
    data = yaml.safe_load(raw)
    lab_id = data["lab"]["id"]
    readme = source_readme(raw, data["lab"]["title"])
    if not readme or not readme.exists():
        return {"lab": lab_id, "error": "no source README"}
    md = readme.read_text(encoding="utf-8", errors="ignore")
    _t, _o, fresh_steps = parse_blocks(md)
    cur_steps = data.get("steps") or []

    # existing generated step diagrams (docker/linux), by step index
    gen_diagrams: dict[int, dict] = {}
    for idx, s in enumerate(cur_steps):
        for b in s.get("blocks") or []:
            img = str(b.get("image") or "")
            if "/animated/step-" in img:
                gen_diagrams[idx] = {"type": "diagram", "image": img, "alt": str(b.get("alt") or "Animated concept diagram")}
                break

    img_root = readme.parent / "images"
    by_basename = {}
    if img_root.exists():
        for f in img_root.rglob("*"):
            if f.is_file():
                by_basename.setdefault(f.name.lower(), f)

    pub_base = ROOT / "frontend/public/labs" / category / lab_id / "images"
    content_base = lab_dir / "images"
    stats = {"images": 0, "animated": 0, "external_dropped": 0, "missing_local": 0}
    new_steps = []
    for idx, fs in enumerate(fresh_steps):
        blocks: list[dict] = []
        for b in fs["blocks"]:
            if is_meta_note(b):
                continue
            if b.get("type") == "diagram" and b.get("image"):
                ref = str(b["image"])
                name = pathlib.PurePosixPath(ref.split("?")[0]).name
                src = by_basename.get(name.lower())
                if src is None:
                    if ref.startswith(("http://", "https://", "data:")):
                        stats["external_dropped"] += 1
                    else:
                        stats["missing_local"] += 1
                    continue
                if category == "aws" and "animated/" in ref.replace("\\", "/"):
                    rel = f"animated/{name}"
                    for base in (pub_base, content_base):
                        dst = base / rel
                        if not dst.exists() and not dry_run:
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, dst)
                    blocks.append({"type": "diagram", "image": f"/labs/{category}/{lab_id}/images/{rel}",
                                   "alt": b.get("alt") or name})
                    stats["animated"] += 1
                else:
                    rel = f"original/{name}"
                    for base in (pub_base, content_base):
                        dst = base / rel
                        if not dst.exists() and not dry_run:
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, dst)
                    blocks.append({"type": "image", "image": f"/labs/{category}/{lab_id}/images/{rel}",
                                   "alt": b.get("alt") or name})
                    stats["images"] += 1
                continue
            blocks.append(b)
        # generated concept diagram: after intro text, before first command/code
        gen = gen_diagrams.get(idx)
        if gen:
            pos = next((i for i, b in enumerate(blocks) if b["type"] in ("command", "code")), len(blocks))
            blocks.insert(pos, gen)
        # keep the CURRENT step id/title when titles roughly match, else fresh
        cur = cur_steps[idx] if idx < len(cur_steps) else {}
        # Preserve verification at the END of the step (§9): do the step first,
        # then verify — a CheckCard on top only invites premature clicks/fails.
        if cur.get("checks") and not any(b.get("type") == "checkCard" for b in blocks):
            blocks.append({"type": "checkCard"})
        new_steps.append({
            "id": cur.get("id") or fs["id"],
            "title": cur.get("title") or fs["title"],
            "checks": cur.get("checks") or [],
            "blocks": blocks,
        })

    report = {
        "lab": lab_id, "steps_fresh": len(fresh_steps), "steps_current": len(cur_steps), **stats,
        "titles_match": [s["title"] for s in new_steps] == [s.get("title") for s in cur_steps],
    }
    if dry_run:
        return report
    data["steps"] = new_steps
    out = (header + "\n" if header else "") + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10**9)
    (lab_dir / "lab.yaml").write_text(out, encoding="utf-8")
    problems = validate_lab_dir(lab_dir)
    if problems:
        report["problems"] = problems
    return report


def main() -> int:
    dry = "--dry-run" in sys.argv
    targets: list[tuple[pathlib.Path, str]] = []
    for cat in ("docker", "linux", "aws"):
        base = ROOT / "content/labs" / cat
        if base.exists():
            targets += [(d, cat) for d in sorted(base.iterdir()) if d.is_dir()]
    # MVP hand lab + Kubernetes Pod lab are already correctly sequenced — skip.
    targets = [(d, c) for d, c in targets if d.name not in ("linux-files-and-directories",)]
    targets = [(d, c) for d, c in targets if c != "kubernetes"]
    for lab_dir, cat in targets:
        r = rebuild(lab_dir, cat, dry)
        print(r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
