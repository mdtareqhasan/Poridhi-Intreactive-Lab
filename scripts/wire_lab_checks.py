#!/usr/bin/env python3
"""Wire deterministic verification checks into the kept simple labs (§9).

Derives per-step checks from each lab's own command blocks (fixed argv lives in
backend/app/checks/registry.py between the AUTO-WIRED markers; lab content only
references check ids). Patterns are deliberately narrow (mkdir/touch/echo>/
chmod/useradd/groupadd/docker pull|run|ps) so every generated check reflects a
real, student-runnable outcome under the lab's profile user. Steps whose outcome
cannot be checked this way keep no checks (no vacuous pass is invented).

Re-runnable: the registry section between markers and the lab.yaml `checks:` +
checkCard blocks are regenerated from current content each run.
Run:  python scripts/wire_lab_checks.py
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.routers.content import validate_lab_dir  # noqa: E402

REGISTRY_PATH = ROOT / "backend/app/checks/registry.py"
BEGIN = "    # --- AUTO-WIRED LAB CHECKS BEGIN (scripts/wire_lab_checks.py) ---"
END = "    # --- AUTO-WIRED LAB CHECKS END ---"

HOME = {"linux": "/home/student", "docker": "/root"}


def expand_path(token: str, home: str) -> str | None:
    tok = token.strip().strip("'\"").rstrip(";")
    if not tok or any(c in tok for c in "*?$`\\"):
        return None
    if tok == "~":
        return home
    if tok.startswith("~/"):
        return home + tok[1:]
    if tok.startswith("$HOME/"):
        return home + tok[5:]
    if tok.startswith("/"):
        return tok
    if tok.startswith("./"):
        tok = tok[2:]
    if "/" in tok or "." in tok:
        return home + "/" + tok
    return None


def last_name_token(line: str, flags_with_values: set[str]) -> str | None:
    toks = line.split()
    out: list[str] = []
    i = 1  # skip command name (possibly after sudo)
    while i < len(toks):
        t = toks[i]
        if t in flags_with_values:
            i += 2
            continue
        if t.startswith("-"):
            i += 1
            continue
        out.append(t.strip("'\""))
        i += 1
    return out[-1] if out else None


def step_checks(lines: list[str], home: str) -> list[tuple[str, str, str]]:
    """Return (kind, argv-or-path-spec, title) tuples — rendered to registry entries."""
    found: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(kind: str, spec: str, title: str) -> None:
        key = (kind, spec)
        if key not in seen and len(found) < 3:
            seen.add(key)
            found.append((kind, spec, title))

    # Cleanup steps end with `docker rm <name>`: the correct post-condition is
    # ABSENCE of the container, not its presence — check that instead of dockername.
    rm_names: set[str] = set()
    for raw in lines:
        ls = raw.strip()
        if ls.startswith("sudo "):
            ls = ls[5:].lstrip()
        m = re.match(r"docker\s+rm\s+(.*)", ls)
        if m:
            toks = [t for t in m.group(1).split() if not t.startswith("-")]
            if toks:
                rm_names.add(toks[-1])

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("sudo "):
            line = line[5:].lstrip()
        m = re.match(r"mkdir\s+(?:-\S+\s+)*(\S+)", line)
        if m and (p := expand_path(m.group(1), home)):
            add("dir", p, f"directory {p.rsplit('/', 1)[-1] or p} exists")
            continue
        m = re.match(r"touch\s+(?:-\S+\s+)*(\S+)", line)
        if m and (p := expand_path(m.group(1), home)):
            add("file", p, f"file {p.rsplit('/', 1)[-1] or p} exists")
            continue
        m = re.match(r"cat\s*>\s*(\S+)", line)
        if m and (p := expand_path(m.group(1), home)):
            add("file", p, f"file {p.rsplit('/', 1)[-1] or p} exists")
            continue
        m = re.match(r"echo\s+(.+?)\s*>>?\s*(\S+)", line)
        if m and (p := expand_path(m.group(2), home)):
            content = m.group(1).strip().strip("'\"")
            if content and not re.search(r"[$`\\]", content) and len(content) <= 60:
                add("contains", f"{p}|{content}", f"{p.rsplit('/', 1)[-1] or p} contains expected text")
            else:
                add("file", p, f"file {p.rsplit('/', 1)[-1] or p} exists")
            continue
        m = re.match(r"chmod\s+(?:-\S+\s+)*([0-7]{3,4})\s+(\S+)", line)
        if m and (p := expand_path(m.group(2), home)):
            add("mode", f"{p}|{m.group(1)}", f"mode of {p.rsplit('/', 1)[-1] or p} is {m.group(1)}")
            continue
        if re.match(r"(useradd|adduser)\s", line):
            name = last_name_token(line, {"-d", "-c", "-G", "-s", "-u", "-g"})
            if name and re.fullmatch(r"[A-Za-z_][\w.-]*", name):
                add("user", name, f"user {name} exists")
            continue
        if re.match(r"groupadd\s", line):
            name = last_name_token(line, {"-g"})
            if name and re.fullmatch(r"[A-Za-z_][\w.-]*", name):
                add("group", name, f"group {name} exists")
            continue
        m = re.match(r"usermod\s+-aG\s+(\S+)\s+(\S+)", line)
        if m:
            add("groupof", f"{m.group(2).strip(chr(39)+chr(34))}|{m.group(1)}", f"{m.group(2)} is in group {m.group(1)}")
            continue
        m = re.match(r"docker\s+pull\s+(\S+)", line)
        if m:
            img = m.group(1).strip()
            needle = img if ":" in img.rsplit("/", 1)[-1] else img + ":latest"
            add("dockerimg", needle, f"image {needle} present")
            continue
        m = re.search(r"--name[= ]([A-Za-z0-9_.-]+)", line)
        if m and re.match(r"docker\s+(run|create)\s", line):
            if m.group(1) in rm_names:
                add("dockerabsent", m.group(1), f"container {m.group(1)} removed")
            else:
                add("dockername", m.group(1), f"container {m.group(1)} exists")
            continue
        m = re.match(r"docker\s+(start|stop|restart)\s+([A-Za-z0-9_.-]+)", line)
        if m:
            if m.group(2) in rm_names:
                add("dockerabsent", m.group(2), f"container {m.group(2)} removed")
            else:
                add("dockername", m.group(2), f"container {m.group(2)} exists")
            continue
        m = re.match(r"docker\s+rm\s+(?:-\S+\s+)*([A-Za-z0-9_.-]+)", line)
        if m:
            add("dockerabsent", m.group(1), f"container {m.group(1)} removed")
            continue
    return found


def entry_code(check_id: str, kind: str, spec: str, title: str) -> str:
    q = lambda s: json.dumps(s)  # noqa: E731 - safe python string literal
    if kind == "dir":
        return f"    {q(check_id)}: _dir_exists({q(spec)}, {q(title)}),"
    if kind == "file":
        return f"    {q(check_id)}: _file_exists({q(spec)}, {q(title)}),"
    if kind == "contains":
        path, needle = spec.split("|", 1)
        return f"    {q(check_id)}: _file_contains({q(path)}, {q(needle)}, {q(title)}),"
    if kind == "mode":
        path, mode = spec.split("|", 1)
        return f"    {q(check_id)}: _mode_equals({q(path)}, {q(mode)}, {q(title)}),"
    if kind == "user":
        return f"    {q(check_id)}: _output_contains([\"id\", {q(spec)}], {q('(' + spec + ')')}, {q(title)}),"
    if kind == "group":
        return f"    {q(check_id)}: _exit0([\"getent\", \"group\", {q(spec)}], {q(title)}),"
    if kind == "groupof":
        user, grp = spec.split("|", 1)
        return f"    {q(check_id)}: _output_contains([\"id\", {q(user)}], {q(grp)}, {q(title)}),"
    if kind == "dockerimg":
        return f"    {q(check_id)}: _output_contains([\"docker\", \"images\", \"--format\", \"{{{{.Repository}}}}:{{{{.Tag}}}}\"], {q(spec)}, {q(title)}),"
    if kind == "dockername":
        return f"    {q(check_id)}: _output_contains([\"docker\", \"ps\", \"-a\", \"--format\", \"{{{{.Names}}}}\"], {q(spec)}, {q(title)}),"
    if kind == "dockerabsent":
        return f"    {q(check_id)}: _docker_absent({q(spec)}, {q(title)}),"
    raise ValueError(kind)


def main() -> int:
    entries: list[str] = []
    total = 0
    for cat in ("linux", "docker"):
        for lab_dir in sorted((ROOT / "content/labs" / cat).iterdir()):
            lab_yaml = lab_dir / "lab.yaml"
            if not lab_yaml.exists() or lab_dir.name == "linux-files-and-directories":
                continue  # MVP lab is hand-wired already
            data = yaml.safe_load(lab_yaml.read_text(encoding="utf-8"))
            home = HOME[cat]
            changed = False
            lab_checks = 0
            for sidx, step in enumerate(data.get("steps") or [], 1):
                lines: list[str] = []
                for b in step.get("blocks") or []:
                    if b.get("type") in ("command", "code") and b.get("code"):
                        lines += str(b["code"]).splitlines()
                found = step_checks(lines, home)
                ids: list[str] = []
                for n, (kind, spec, title) in enumerate(found, 1):
                    cid = f"{lab_dir.name[:24]}-s{sidx}-{kind[:4]}{n}"[:64]
                    ids.append(cid)
                    entries.append(f"    # {data['lab']['id']} step {sidx}")
                    entries.append(entry_code(cid, kind, spec, title))
                    lab_checks += 1
                # Only replace when patterns matched: a step with no derivable check
                # keeps any manually-attached checks (compose/performance packs).
                if ids and ids != (step.get("checks") or []):
                    step["checks"] = ids
                    changed = True
                if ids and not any(b.get("type") == "checkCard" for b in step.get("blocks") or []):
                    # Verification comes AFTER the step content, never before it —
                    # students must do the step first, then Verify at the end.
                    step["blocks"] = list(step.get("blocks") or []) + [{"type": "checkCard"}]
                    changed = True
            if changed:
                header = "\n".join(l for l in lab_yaml.read_text(encoding="utf-8").splitlines() if l.startswith("#"))
                out = (header + "\n" if header else "") + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10**9)
                lab_yaml.write_text(out, encoding="utf-8")
            problems = validate_lab_dir(lab_dir)
            print(f"{lab_dir.name}: {lab_checks} checks" + (f" PROBLEMS {problems}" if problems else ""))
            total += lab_checks

    text = REGISTRY_PATH.read_text(encoding="utf-8")
    section = BEGIN + "\n" + "\n".join(entries) + ("\n" if entries else "") + END
    if BEGIN in text and END in text:
        pre, rest = text.split(BEGIN, 1)
        _old, post = rest.split(END, 1)
        text = pre + section + post
    else:
        text = text.replace("\n}\n\n\ndef known", "\n" + section + "\n}\n\n\ndef known", 1)
    REGISTRY_PATH.write_text(text, encoding="utf-8")
    print("total wired checks:", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
