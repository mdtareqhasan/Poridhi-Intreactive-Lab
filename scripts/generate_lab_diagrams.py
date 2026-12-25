#!/usr/bin/env python3
"""Regenerate per-step animated CONCEPT diagrams for Docker + Linux labs.

Pattern follows the AWS labs (docs/AWS EKS Labs + content/labs/aws):
  * one animated SVG per step, embedded at the step start, descriptive alt text
  * diagrams are COMPONENT maps, not generic templates: named entities with
    concrete details (paths, ports, image names, users, perms...) inside
    containment zones, actions as labelled flows with moving dots, a summary
    pill, and a one-sentence takeaway caption (AWS vpc-map style, 800x440).
  * original lab screenshots preserved in images/original/ (image blocks)

Written to BOTH trees: content/labs/... (source of truth) and
frontend/public/labs/... (served by Vite at /labs/...).
Run:  python scripts/generate_lab_diagrams.py [--module docker|linux|all]
Never hand-edit a generated SVG — edit this file and re-run.
"""
from __future__ import annotations

import pathlib
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote
from xml.sax.saxutils import escape

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "labs"
PUBLIC = ROOT / "frontend" / "public" / "labs"

INK, MUTED, ACCENT = "#EEEFE5", "#9DA193", "#B0B3FC"
SUCCESS, WARNING, DANGER, BLUE = "#94C7A0", "#E8B187", "#FF9198", "#8AA8D8"
TYPE_COLOR = {"ACTOR": INK, "ENGINE": SUCCESS, "STORAGE": WARNING, "CONTAINER": BLUE,
              "NETWORK": ACCENT, "SECURITY": DANGER, "FILE": "#C8CBBE", "PROCESS": SUCCESS,
              "RESULT": SUCCESS, "REGISTRY": ACCENT, "RESOURCE": WARNING}

HEAD = """<style>
 text{font-family:Inter,system-ui,'Segoe UI',sans-serif}
 .mono{font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace}
 .lbl{font-size:14px;font-weight:700;fill:#EEEFE5;paint-order:stroke fill;stroke:#151614;stroke-width:3px;stroke-linejoin:round}
 .sub{font-size:11px;font-weight:600;fill:#9DA193;paint-order:stroke fill;stroke:#151614;stroke-width:2.6px;stroke-linejoin:round}
 .cap{font-size:12px;font-weight:600;fill:#9DA193}
 .ttl{font-size:16px;font-weight:700;fill:#EEEFE5}
 .sty{font-size:12px;font-weight:600;fill:#9DA193}
 @keyframes blink{0%,100%{opacity:1}50%{opacity:.25}} .health{animation:blink 2s ease-in-out infinite}
 @keyframes popin{0%{transform:scale(.94)}100%{transform:scale(1)}}
 .pop{animation:popin .5s cubic-bezier(.32,.72,.28,1) both;transform-box:fill-box;transform-origin:center}
 @media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
<defs>
<pattern id="hatch" width="24" height="24" patternUnits="userSpaceOnUse"><rect width="24" height="24" fill="#151614"/><circle cx="3" cy="3" r="1.1" fill="#2A2C28"/></pattern>
<marker id="arr" markerWidth="14" markerHeight="14" refX="10" refY="4.5" orient="auto"><path d="M0,0 L11,4.5 L0,9 Z" fill="#EEEFE5"/></marker>
<marker id="arrG" markerWidth="14" markerHeight="14" refX="10" refY="4.5" orient="auto"><path d="M0,0 L11,4.5 L0,9 Z" fill="#94C7A0"/></marker>
<marker id="arrA" markerWidth="14" markerHeight="14" refX="10" refY="4.5" orient="auto"><path d="M0,0 L11,4.5 L0,9 Z" fill="#B0B3FC"/></marker>
<marker id="arrW" markerWidth="14" markerHeight="14" refX="10" refY="4.5" orient="auto"><path d="M0,0 L7,4.5 L0,9 Z" fill="#E8B187"/></marker>
</defs>"""
MARK = {"arr": INK, "arrG": SUCCESS, "arrA": ACCENT, "arrW": WARNING}


def trunc(text, n):
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def wrap(text, width):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def slugify(text, n=34):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:n].rstrip("-") or "step"


def icon_laptop(x, y):
    return (f'<rect x="{x+3}" y="{y+4}" width="32" height="22" rx="2" fill="#22232A" stroke="{INK}" stroke-width="1.4"/>'
            f'<circle cx="{x+8}" cy="{y+9}" r="1.5" fill="{DANGER}"/><circle cx="{x+13}" cy="{y+9}" r="1.5" fill="{WARNING}"/><circle cx="{x+18}" cy="{y+9}" r="1.5" fill="{SUCCESS}"/>'
            f'<text x="{x+8}" y="{y+20}" font-size="9" font-weight="700" fill="{ACCENT}">&gt;</text>'
            f'<rect x="{x+15}" y="{y+16}" width="15" height="2.5" fill="{MUTED}"/>'
            f'<path d="M{x} {y+28} L{x+38} {y+28} L{x+34} {y+33} L{x+4} {y+33} Z" fill="#34362E" stroke="{INK}"/>')

def icon_whale(x, y):
    return (f'<rect x="{x+3}" y="{y+2}" width="11" height="8" rx="1.5" fill="{BLUE}" stroke="#151614"/>'
            f'<rect x="{x+16}" y="{y+2}" width="11" height="8" rx="1.5" fill="{BLUE}" stroke="#151614"/>'
            f'<rect x="{x+9}" y="{y-3}" width="11" height="8" rx="1.5" fill="{BLUE}" stroke="#151614"/>'
            f'<path d="M{x+2} {y+25} C{x+8} {y+13} {x+24} {y+10} {x+33} {y+17} C{x+37} {y+21} {x+34} {y+28} {x+26} {y+29} L{x+13} {y+29} C{x+6} {y+29} {x+1} {y+27} {x+2} {y+25} Z" fill="#2496ED" stroke="#151614"/>'
            f'<path d="M{x+32} {y+17} L{x+39} {y+11} L{x+38} {y+21} L{x+33} {y+21} Z" fill="#2496ED" stroke="#151614"/>'
            f'<circle cx="{x+11}" cy="{y+20}" r="1.7" fill="#151614"/>'
            f'<path d="M{x+13} {y+25} q4 -3 8 0 t8 0" fill="none" stroke="{ACCENT}" stroke-width="1.4"/>')

def icon_container(x, y):
    return (f'<polygon points="{x+19},{y+1} {x+36},{y+10} {x+19},{y+19} {x+2},{y+10}" fill="{BLUE}" stroke="#151614"/>'
            f'<polygon points="{x+2},{y+10} {x+19},{y+19} {x+19},{y+35} {x+2},{y+26}" fill="#5B7DB1" stroke="#151614"/>'
            f'<polygon points="{x+36},{y+10} {x+19},{y+19} {x+19},{y+35} {x+36},{y+26}" fill="#2F4A75" stroke="#151614"/>'
            f'<path d="M{x+10} {y+6} L{x+19} {y+11} L{x+28} {y+6}" fill="none" stroke="#151614" stroke-width="1.2" opacity="0.55"/>')

def icon_folder(x, y):
    return (f'<path d="M{x+2} {y+12} L{x+15} {y+12} L{x+18} {y+16} L{x+36} {y+16} L{x+36} {y+32} L{x+2} {y+32} Z" fill="{WARNING}" stroke="#151614"/>'
            f'<path d="M{x+2} {y+22} H{x+36}" stroke="#151614" stroke-width="1.2" opacity="0.45"/>')

def icon_database(x, y):
    return (f'<path d="M{x+6} {y+7} V{y+27} A13 5 0 0 0 {x+32} {y+27} V{y+7}" fill="{WARNING}" opacity="0.85" stroke="#151614"/>'
            f'<ellipse cx="{x+19}" cy="{y+7}" rx="13" ry="5" fill="{WARNING}" stroke="#151614"/>'
            f'<path d="M{x+6} {y+17} A13 5 0 0 0 {x+32} {y+17}" fill="none" stroke="#151614" stroke-width="1.2" opacity="0.55"/>')

def icon_globe(x, y):
    return (f'<circle cx="{x+19}" cy="{y+17}" r="14" fill="{ACCENT}" opacity="0.18"/>'
            f'<circle cx="{x+19}" cy="{y+17}" r="14" fill="none" stroke="{ACCENT}" stroke-width="1.6"/>'
            f'<ellipse cx="{x+19}" cy="{y+17}" rx="6" ry="14" fill="none" stroke="{ACCENT}" stroke-width="1.2"/>'
            f'<path d="M{x+6} {y+17} H{x+32} M{x+9} {y+10} H{x+29} M{x+9} {y+24} H{x+29}" stroke="{ACCENT}" stroke-width="1.1" opacity="0.75"/>')

def icon_shield(x, y):
    return (f'<path d="M{x+19} {y+2} L{x+33} {y+7} V{y+19} C{x+33} {y+28} {x+26} {y+33} {x+19} {y+36} C{x+12} {y+33} {x+5} {y+28} {x+5} {y+19} V{y+7} Z" fill="{DANGER}" opacity="0.18" stroke="{DANGER}" stroke-width="1.7"/>'
            f'<polyline points="{x+12},{y+19} {x+17},{y+24} {x+27},{y+13}" fill="none" stroke="{DANGER}" stroke-width="2.2"/>')

def icon_gear(x, y):
    teeth = "".join(
        f'<rect x="{x+16}" y="{y+1}" width="6" height="9" rx="1.5" fill="{SUCCESS}" transform="rotate({a} {x+19} {y+18})"/>'
        for a in range(0, 360, 45))
    return teeth + f'<circle cx="{x+19}" cy="{y+18}" r="9" fill="#22232A" stroke="{SUCCESS}" stroke-width="1.6"/><circle cx="{x+19}" cy="{y+18}" r="3.2" fill="{SUCCESS}"/>'

def icon_monitor(x, y):
    return (f'<rect x="{x+3}" y="{y+4}" width="32" height="22" rx="2" fill="#22232A" stroke="{SUCCESS}" stroke-width="1.5"/>'
            f'<polyline points="{x+11},{y+15} {x+17},{y+21} {x+28},{y+9}" fill="none" stroke="{SUCCESS}" stroke-width="2.4"/>'
            f'<path d="M{x+19} {y+26} V{y+30} M{x+11} {y+32} H{x+27}" stroke="{SUCCESS}" stroke-width="1.6"/>')

def icon_terminal(x, y):
    return (f'<rect x="{x+2}" y="{y+5}" width="34" height="24" rx="3" fill="#0B0C0A" stroke="{INK}" stroke-width="1.4"/>'
            f'<text x="{x+8}" y="{y+19}" font-size="10" font-weight="700" fill="{SUCCESS}">&gt;</text>'
            f'<rect x="{x+16}" y="{y+20}" width="12" height="2.5" fill="{SUCCESS}"/>'
            f'<rect x="{x+8}" y="{y+24}" width="18" height="2.5" fill="{MUTED}"/>')

def icon_stack(x, y):
    rects = "".join(
        f'<rect x="{x+6}" y="{y+o}" width="26" height="8" rx="3" fill="{ACCENT}" opacity="0.85" stroke="#151614"/>'
        for o in (2, 12, 22))
    return rects

def icon_bars(x, y):
    return (f'<rect x="{x+6}" y="{y+18}" width="6" height="14" fill="{WARNING}" stroke="#151614"/>'
            f'<rect x="{x+16}" y="{y+10}" width="6" height="22" fill="{SUCCESS}" stroke="#151614"/>'
            f'<rect x="{x+26}" y="{y+14}" width="6" height="18" fill="{ACCENT}" stroke="#151614"/>'
            f'<path d="M{x+3} {y+32} H{x+35}" stroke="{INK}" stroke-width="1.4"/>')


def clean_md(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", str(text))
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


class Diagram:
    def __init__(self, lab_title, step_title, step_no, module):
        self.module = module
        self.e = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 440" role="img">', HEAD,
                  '<rect width="800" height="440" fill="url(#hatch)"/>',
                  f'<text x="30" y="34" class="ttl">{escape(trunc(lab_title, 52))}</text>',
                  f'<text x="30" y="56" class="sty">{escape(trunc(step_title, 70))}</text>',
                  f'<rect x="694" y="16" width="76" height="24" rx="12" fill="#22231F" stroke="{ACCENT}" stroke-width="1.3"/>'
                  f'<text x="732" y="32" text-anchor="middle" font-size="11" font-weight="700" fill="{ACCENT}">STEP {step_no}</text>']
        self.comps = []

    def text(self, x, y, s, size=12, fill=INK, anchor="start", cls="lbl", mono=False):
        cl = ("mono " if mono else "") + cls
        self.e.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cl}" font-size="{size}" fill="{fill}">{escape(s)}</text>')

    def zone(self, x, y, w, h, label, color):
        self.e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{color}" fill-opacity="0.11" '
                      f'stroke="{color}" stroke-width="2.2" stroke-dasharray="9 6"/>'
                      f'<text x="{x+14}" y="{y+23}" font-size="13" font-weight="700" fill="{color}">{escape(trunc(label, 40))}</text>')

    def comp(self, x, y, w, h, ctype, name, details=(), delay=0.0, name_size=15):
        color = TYPE_COLOR.get(ctype, INK)
        # Real-component icon, top-right inside the component box (wide boxes only).
        icon_fn = {
            "ACTOR": icon_laptop, "CONTAINER": icon_container, "FILE": icon_folder,
            "STORAGE": icon_database, "NETWORK": icon_globe, "SECURITY": icon_shield,
            "PROCESS": icon_gear, "RESULT": icon_monitor, "REGISTRY": icon_stack,
            "RESOURCE": icon_bars,
        }.get(ctype)
        if ctype == "ENGINE":
            icon_fn = icon_whale if self.module == "docker" else icon_terminal
        icon = icon_fn(x + w - 46, y + 7) if (icon_fn and w >= 150) else ""
        name_chars = max(8, int(((w - 72) if icon else w) / 8.6))
        p = [f'<g class="pop" style="animation-delay:{delay:.2f}s">'
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#1C1D1A" fill-opacity="0.97" stroke="{color}" stroke-width="1.8"/>'
             f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{color}"/>'
             f'<text x="{x+16}" y="{y+19}" font-size="9.5" font-weight="700" letter-spacing="1.5" fill="{color}">{ctype}</text>'
             f'<text x="{x+16}" y="{y+40}" class="lbl" font-size="{name_size}">{escape(trunc(name, name_chars))}</text>' + icon]
        for i, ln in enumerate(details[:3]):
            p.append(f'<text x="{x+16}" y="{y+59+i*16}" class="sub mono" font-size="11">{escape(trunc(ln, max(14, int((w-26)/7.4))))}</text>')
        p.append("</g>")
        self.e.append("\n".join(p))
        self.comps.append((ctype, name, details[0] if details else ""))
        return self

    def flow(self, pts, label=None, marker="arrG", both=False, label_at=None):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        ms = f' marker-start="url(#{marker})"' if both else ""
        self.e.append(f'<path d="{d}" fill="none" stroke="{MARK[marker]}" stroke-width="1.8" marker-end="url(#{marker})"{ms}/>'
                      f'<circle r="4" fill="{SUCCESS}" stroke="{INK}" stroke-width="1">'
                      f'<animateMotion dur="2.2s" repeatCount="indefinite" path="{d}"/></circle>')
        if label:
            lx, ly = label_at or ((pts[0][0] + pts[-1][0]) / 2, pts[0][1] - 10)
            label = trunc(label, 30)
            # Solid backdrop behind the label: on short arrows the text would otherwise
            # straddle box/zone borders and collide with other text (overlap bug).
            tw = len(label) * 6.9 + 12
            self.e.append(f'<rect x="{lx - tw/2:.0f}" y="{ly - 14:.0f}" width="{tw:.0f}" height="19" rx="4" fill="#151614" fill-opacity="0.92"/>')
            self.text(lx, ly, label, 11.5, MARK[marker], "middle")
        return self

    def pill(self, cx, y, text, color=ACCENT, w=None):
        w = w or min(640, max(150, len(text) * 7.6 + 36))
        x = cx - w / 2
        self.e.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="26" rx="13" fill="#151614" stroke="{color}" stroke-width="1.6"/>'
                      f'<text x="{cx}" y="{y+17}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{color}">{escape(trunc(text, int(w/7.4)))}</text>')
        return self

    def action_bar(self, cmd):
        if not cmd:
            return
        self.e.append(f'<rect x="110" y="368" width="580" height="30" rx="8" fill="#22232A" stroke="{INK}" stroke-width="1.4"/>'
                      f'<circle cx="130" cy="383" r="4" fill="{SUCCESS}" class="health"/>'
                      f'<text x="146" y="387" class="mono" font-size="12" fill="{INK}">{escape(trunc(cmd, 76))}</text>')

    def caption(self, s):
        self.text(400, 424, trunc(s, 104), 12, MUTED, "middle", "cap")

    def render(self, alt):
        self.e[0] = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 440" role="img" '
                     f'aria-label="{escape(alt, {chr(34): "&quot;"})}"><title>{escape(trunc(alt, 120))}</title>')
        self.e.append("</svg>")
        return "\n".join(self.e)


# ---------------------------------------------------------------- entities
def step_data(step):
    cmds, texts = [], []
    for b in step.get("blocks") or []:
        if b.get("type") in ("command", "code") and b.get("code"):
            cmds += [ln.strip() for ln in str(b["code"]).splitlines() if ln.strip() and not ln.strip().startswith("#")]
        md = clean_md(b.get("md") or b.get("text") or "")
        if md:
            texts.append(md)
        texts += [clean_md(i) for i in (b.get("items") or [])]
    return {"cmds": cmds, "texts": texts, "all": " ".join(cmds + texts)}


def entities(lab, step, data, module):
    alltxt = data["all"] + " " + lab.get("title", "") + " " + step.get("title", "")
    paths = []
    for m in re.finditer(r"(?:~/|/)[A-Za-z0-9_./~*-]+", alltxt):
        pth = m.group(0).rstrip(".,;:)")
        if len(pth) > 2 and pth not in paths:
            paths.append(pth)
    m = re.search(r"--name[= ]([A-Za-z0-9_.-]+)", alltxt)
    container = m.group(1) if m else ("web" if "nginx" in alltxt else "app")
    m = re.search(r"\b(nginx|ubuntu|alpine|node|postgres|mysql|redis|httpd|busybox|python|flask)(?::[\w.-]+)?\b", " ".join(data["cmds"]))
    image = m.group(0) if m else {"docker": "nginx:latest", "linux": "ubuntu:22.04"}[module]
    m = re.search(r"-p\s+(\d+:\d+)", alltxt)
    port = m.group(1) if m else "8000:80"
    vols = re.findall(r"(?:-v|--volume[= ]|type=volume,src=)([A-Za-z0-9_.-]+)", alltxt)
    m = re.search(r"(?:useradd|adduser|usermod\s+-aG\s+\w+\s+)(\S+)", alltxt)
    user = (m.group(1).strip("`\"'") if m else "alex")
    m = re.search(r"\b([0-7]{3,4})\b", " ".join(data["cmds"]))
    perm = m.group(1) if m else ("755" if "chmod" in alltxt else "rwxr-xr-x")
    m = re.search(r"systemctl\s+\w+\s+([A-Za-z0-9_.-]+)", alltxt)
    files = [p for p in paths if "." in p.rsplit("/", 1)[-1]]
    return {"paths": paths, "files": files or paths[:2], "container": container, "image": image,
            "port": port, "volumes": vols, "user": user, "perm": perm,
            "service": (m.group(1) if m else "sshd"), "cmd0": data["cmds"][0] if data["cmds"] else "",
            "all": alltxt}


# ---------------------------------------------------------------- archetypes
def build(lab, step, idx, total, module):
    data, E = step_data(step), None
    E = entities(lab, step, data, module)
    title_all = (lab.get("title", "") + " " + step.get("title", "")).lower()
    st = step.get("title", "").lower()
    d = Diagram(lab.get("title", ""), step.get("title", ""), idx + 1, module)
    first_cmd = E["cmd0"]

    def is_recap():
        return any(k in st for k in ("conclusion", "recap", "summary")) or (idx == total - 1 and not data["cmds"])

    if is_recap():
        titles = [re.sub(r"^(step\s*\d+\s*[:.-]\s*)", "", s.get("title", ""), flags=re.I) for s in LAB_STEPS_GLOBAL][:5]
        while len(titles) < 3:
            titles.append(module)
        d.e.append(f'<path d="M55 232 L745 232" stroke="{SUCCESS}" stroke-width="2.4" class="dashanim" marker-end="url(#arrG)"/>')
        d.e.append('<style>@keyframes dashmove{to{stroke-dashoffset:-24}} .dashanim{stroke-dasharray:7 5;animation:dashmove 1.2s linear infinite}</style>')
        n = len(titles)
        for i, tt in enumerate(titles):
            x = 85 + i * (630 / max(1, n - 1)) if n > 1 else 400
            col = [ACCENT, SUCCESS, WARNING, BLUE, INK][i % 5]
            d.e.append(f'<circle cx="{x:.0f}" cy="232" r="10" fill="{col}" stroke="#151614" stroke-width="2"/>'
                       f'<text x="{x:.0f}" y="237" text-anchor="middle" font-size="11" font-weight="700" fill="#151614">{i+1}</text>')
            d.comp(max(28, x - 82), 105 if i % 2 == 0 else 265, 164, 66, "STEP", tt, [], i * 0.12, 12)
        d.caption("One journey: every step above feeds the next — this recap is the whole lab.")
        alt = trunc(f"Animated recap diagram for “{lab.get('title','')}”: " + " → ".join(titles[:4]) + ".", 240)
        return d.render(alt), alt

    # ---------- DOCKER ----------
    if module == "docker" and "mount" in title_all:
        conf = next((p for p in E["files"] if p.endswith(".conf")), "~/example.conf")
        log = next((p for p in E["files"] if p.endswith(".log")), "~/example.log")
        d.zone(25, 88, 305, 245, "Host filesystem", ACCENT)
        d.zone(470, 88, 305, 245, f"Container · {E['container']}", BLUE)
        d.comp(42, 128, 270, 84, "FILE", conf.rsplit("/", 1)[-1], [conf, "edited on the host"], 0.0)
        d.comp(42, 232, 270, 84, "FILE", log.rsplit("/", 1)[-1], [log, "nginx writes access logs"], 0.15)
        d.comp(487, 128, 270, 84, "FILE", "/etc/nginx/conf.d/default.conf", ["mounted from host conf"], 0.3)
        d.comp(487, 232, 270, 84, "PROCESS", "nginx worker", [f"listens :{E['port'].split(':')[-1]} · writes logs"], 0.45)
        d.e.append(f'<rect x="348" y="150" width="104" height="140" rx="10" fill="#22232A" stroke="{SUCCESS}" stroke-width="1.8"/>'
                   f'<text x="400" y="178" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="1.2" fill="{SUCCESS}">DOCKER RUN</text>'
                   f'<text x="400" y="202" text-anchor="middle" class="lbl" font-size="13">--mount</text>'
                   f'<text x="400" y="224" text-anchor="middle" class="sub mono" font-size="11">type=bind</text>'
                   f'<text x="400" y="244" text-anchor="middle" class="sub mono" font-size="11">src → dst</text>')
        d.flow([(312, 170), (348, 170)], "src", "arrA")
        d.flow([(452, 170), (487, 170)], "dst", "arrG")
        d.flow([(452, 274), (487, 274)], "same file", "arrG")
        ro = "readonly" in title_all or "read-only" in (st + first_cmd).lower()
        d.pill(400, 338, "readonly=true · container cannot write conf" if ro else "one file · two views · edit once, seen everywhere", WARNING if ro else SUCCESS)
        d.caption("Bind mount = host path grafted into the container at the same moment — not a copy.")
        d.action_bar(first_cmd)
    elif module == "docker" and ("volume" in title_all or "in-memory" in title_all):
        vol = E["volumes"][0] if E["volumes"] else "data-vol"
        d.zone(25, 88, 455, 245, "Docker storage", WARNING)
        d.comp(42, 128, 415, 86, "STORAGE", vol, ["/var/lib/docker/volumes/" + vol + "/_data", "survives `docker rm`"], 0.0)
        d.comp(42, 234, 415, 82, "CONTAINER", "writable layer (container)", ["private · discarded with the container"], 0.2)
        d.zone(520, 88, 255, 245, "Container · " + E["container"], BLUE)
        d.comp(537, 128, 220, 180, "PROCESS", "app process", ["writes to the mounted path", "reads it back next start"], 0.4)
        d.pill(400, 338, "volume persists · writable layer dies with the container", WARNING)
        d.caption("Volumes live outside the container — delete the container, keep the data.")
        d.action_bar(first_cmd)
    elif module == "docker" and any(k in title_all for k in ("compose", "multi-container")):
        d.comp(190, 88, 420, 72, "FILE", "docker-compose.yml", ["services · networks · volumes"], 0.0)
        d.comp(40, 205, 225, 115, "CONTAINER", "app service", [E["image"], "depends_on: db"], 0.2)
        d.comp(535, 205, 225, 115, "STORAGE", "db service + volume", ["postgres / data volume"], 0.35)
        d.flow([(320, 160), (165, 205)], "builds", "arrA")
        d.flow([(480, 160), (640, 205)], "builds", "arrG")
        d.pill(400, 338, "one file · `docker compose up` · whole stack together", ACCENT)
        d.caption("Compose declares the whole stack once — services, network and volumes start together.")
        d.action_bar(first_cmd or "docker compose up -d")
    elif module == "docker" and any(k in title_all for k in ("network", "communication", "connect")):
        net = "custom bridge" if "custom" in title_all else "bridge"
        d.zone(60, 88, 680, 250, f"Docker network · {net}", ACCENT)
        d.comp(90, 130, 245, 130, "CONTAINER", E["container"], [E["image"], "IP: 172.18.0.2 (example)"], 0.0)
        other = "db" if "db" in E["all"] else "web-2"
        d.comp(465, 130, 245, 130, "CONTAINER", other, ["reachable by container NAME", "IP: 172.18.0.3 (example)"], 0.2)
        d.flow([(335, 195), (465, 195)], f"curl {other}:80", "arrA", both=True)
        d.pill(400, 292, f"published: host:{E['port'].split(':')[0]} → container:{E['port'].split(':')[-1]}  (-p)", SUCCESS)
        d.caption("Containers on one network reach each other by name — DNS is built in.")
        d.action_bar(first_cmd)
    elif module == "docker" and any(k in title_all for k in ("build", "image layers", "layer sharing", "digest", "multi-stage", "commit", "create own", "image attributes", "size")):
        d.comp(30, 125, 190, 170, "FILE", "Dockerfile + context", ["app files · .dockerignore"], 0.0)
        d.comp(262, 165, 165, 95, "ENGINE", "docker build", ["runs each instruction"], 0.2)
        layers = ["layer 1 · base image", "layer 2 · dependencies", "layer 3 · app code"]
        for i, lb in enumerate(layers):
            d.e.append(f'<rect x="470" y="{100+i*58}" width="300" height="44" rx="9" fill="#22232A" stroke="{[WARNING,SUCCESS,ACCENT][i]}" stroke-width="1.7"/>'
                       f'<text x="488" y="{128+i*58}" class="lbl" font-size="12.5">{escape(lb)}</text>')
        d.comp(470, 282, 300, 62, "RESULT", E["image"], ["read-only layers · cached"], 0.5, 13)
        d.flow([(220, 210), (262, 210)], "builds", "arrA")
        d.flow([(427, 195), (470, 160)], "stacks", "arrG")
        d.flow([(620, 262), (620, 282)], None, "arrG")
        d.caption("Each instruction adds a cached layer — change the last layer, reuse the rest.")
        d.action_bar(first_cmd or "docker build -t " + E["image"] + " .")
    elif module == "docker" and any(k in title_all for k in ("search", "filter", "hub")):
        d.comp(30, 140, 185, 165, "ACTOR", "You (CLI)", [first_cmd[:34] or "docker search …"], 0.0, 13)
        d.comp(300, 110, 215, 225, "REGISTRY", "Docker Hub" if "hub" in title_all else "Image store", ["nginx · ubuntu · node …", "tags + digests"], 0.2)
        d.comp(585, 140, 185, 165, "RESULT", "matching images", ["name · tag · size", "then: docker pull"], 0.4, 13)
        d.flow([(215, 222), (300, 222)], "search / filter", "arrA")
        d.flow([(515, 222), (585, 222)], "listed", "arrG")
        d.caption("The filter narrows the catalogue before you pull — name, tag and size decide.")
        d.action_bar(first_cmd)
    elif module == "docker":  # docker lifecycle default
        state = "Running" if any(k in st for k in ("run", "start", "exec", "monitor")) else \
                "Stopped" if any(k in st for k in ("stop", "kill", "restart", "supervisor")) else "Created"
        d.comp(30, 140, 190, 175, "ACTOR", "You (CLI)", [trunc(first_cmd, 26) or "docker …"], 0.0, 13)
        d.zone(252, 95, 268, 240, "Docker Engine", SUCCESS)
        d.e.append(icon_whale(470, 98))
        for i, sname in enumerate(["Created", "Running", "Stopped"]):
            col = SUCCESS if sname == state else MUTED
            d.e.append(f'<rect x="278" y="{135+i*62}" width="216" height="46" rx="9" fill="#22232A" stroke="{col}" stroke-width="1.8"/>'
                       f'<text x="386" y="{164+i*62}" text-anchor="middle" font-size="12.5" font-weight="700" fill="{col}">{sname}</text>')
        d.comp(552, 140, 218, 175, "CONTAINER", E["container"], [E["image"], "PID 1 = app process"], 0.35, 13)
        d.flow([(220, 228), (252, 228)], "docker " + trunc(((first_cmd.split()[1] if len(first_cmd.split()) > 1 else "run")), 12), "arrA")
        d.flow([(520, 228), (552, 228)], state.lower(), "arrG")
        d.caption(f"Engine owns the state ({state.lower()} now) — the container is just its process.")
        d.action_bar(first_cmd)

    # ---------- LINUX ----------
    if module == "linux" and is_recap():
        titles = [re.sub(r"^(step\s*\d+\s*[:.-]\s*)", "", s.get("title", ""), flags=re.I) for s in LAB_STEPS_GLOBAL][:5]
        while len(titles) < 3:
            titles.append(module)
        d.e.append(f'<path d="M55 232 L745 232" stroke="{SUCCESS}" stroke-width="2.4" class="dashanim" marker-end="url(#arrG)"/>')
        n = len(titles)
        for i, tt in enumerate(titles):
            x = 85 + i * (630 / max(1, n - 1)) if n > 1 else 400
            col = [ACCENT, SUCCESS, WARNING, BLUE, INK][i % 5]
            d.e.append(f'<circle cx="{x:.0f}" cy="232" r="10" fill="{col}" stroke="#151614" stroke-width="2"/>'
                       f'<text x="{x:.0f}" y="237" text-anchor="middle" font-size="11" font-weight="700" fill="#151614">{i+1}</text>')
            by = 105 if i % 2 == 0 else 265
            d.comp(max(28, x - 82), by, 164, 66, "STEP", tt, [], i * 0.12, 12)
            d.flow([(x, 232), (x, by + (66 if by < 232 else 0))], None, "arrG") if False else None
        d.caption("One journey: every step above feeds the next — this recap is the whole lab.")
    elif module == "linux" and any(k in title_all for k in ("permission",)):
        perm = E["perm"] if len(E["perm"]) >= 3 else "rwxr-xr-x"
        target = E["paths"][0] if E["paths"] else "/home/alex/report.txt"
        d.comp(220, 92, 360, 92, "FILE", target.rsplit("/", 1)[-1], [target, f"mode {perm} · owner alex:devs"], 0.0)
        who = [("Owner", perm[0:3] if len(perm) == 9 else "rwx"), ("Group", perm[3:6] if len(perm) == 9 else "r-x"), ("Others", perm[6:9] if len(perm) == 9 else "r--")]
        for i, (nm, bits) in enumerate(who):
            x = 35 + i * 255
            d.comp(x, 225, 230, 105, "ACTOR", nm, [bits, "r · w · x = read/write/execute"], 0.15 + i * 0.15)
            d.flow([(400, 184), (x + 115, 225)], None, "arrW")
        d.pill(400, 336, "chmod changes the mode · chown changes owner:group", WARNING)
        d.caption("Nine bits, three audiences — every access decision is owner, group or others.")
        d.action_bar(first_cmd or "chmod 755 file")
    elif module == "linux" and any(k in title_all for k in ("user", "sudo", "skel", "group")):
        d.comp(30, 160, 175, 150, "ACTOR", "root (admin)", ["useradd · usermod", "passwd · chage"], 0.0)
        rows = [("/etc/passwd", "account + home + shell"), ("/etc/shadow", "password hash (root only)"), ("/etc/group", "groups + members")]
        for i, (nm, det) in enumerate(rows):
            d.comp(245, 100 + i * 82, 265, 68, "FILE", nm, [det], 0.15 + i * 0.12, 13)
        right = "sudoers" if "sudo" in title_all else "HOME " + "/" + ("" if "skel" in title_all else "home/")
        d.comp(550, 160, 220, 150, "RESULT", ("NEW HOME (from /etc/skel)" if "skel" in title_all else ("/etc/sudoers.d/" if "sudo" in title_all else "/home/" + E["user"])),
               [E["user"] + " · shell /bin/bash", "can sudo: " + ("yes (wheel/sudo)" if "sudo" in title_all else "no")], 0.5, 13)
        d.flow([(205, 235), (245, 235)], "creates", "arrA")
        d.flow([(510, 235), (550, 235)], "one account, three files", "arrG")
        d.caption("An account is three files agreeing with each other — passwd, shadow and group.")
        d.action_bar(first_cmd)
    elif module == "linux" and any(k in title_all for k in ("firewall", "ufw", "iptables")):
        tool = "iptables" if "iptables" in title_all else "UFW"
        d.comp(30, 165, 170, 130, "ACTOR", "Incoming packet", ["src → dst :22 / :80"], 0.0, 13)
        d.comp(250, 105, 300, 215, "SECURITY", tool + " rules", ["INPUT · allow 22/tcp", "INPUT · allow 80/tcp", "deny by default"], 0.2)
        verdict = "DROP" if any(k in st for k in ("drop", "deny", "block", "default")) else "ACCEPT"
        d.e.append(f'<rect x="590" y="165" width="180" height="130" rx="10" fill="#22232A" stroke="{SUCCESS if verdict=="ACCEPT" else DANGER}" stroke-width="2"/>'
                   f'<text x="680" y="205" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="1.5" fill="{SUCCESS if verdict=="ACCEPT" else DANGER}">VERDICT</text>'
                   f'<text x="680" y="245" text-anchor="middle" font-size="22" font-weight="700" fill="{SUCCESS if verdict=="ACCEPT" else DANGER}">{verdict}</text>'
                   f'<text x="680" y="272" text-anchor="middle" class="sub" font-size="11">{"reaches the service" if verdict=="ACCEPT" else "silently discarded"}</text>')
        d.flow([(200, 230), (250, 230)], "checked", "arrW")
        d.flow([(550, 230), (590, 230)], "first match wins", "arrG")
        d.pill(400, 340, "order matters · ACCEPT lets it in, DROP tells no one", DANGER)
        d.caption("A firewall is an ordered list — the first matching rule decides the packet's fate.")
        d.action_bar(first_cmd or ("sudo ufw allow 22" if tool == "UFW" else "sudo iptables -L"))
    elif module == "linux" and any(k in title_all for k in ("pipe", "redirection")):
        d.comp(30, 150, 210, 160, "PROCESS", "command 1", ["stdout →", trunc(first_cmd, 30) or "ls -la"], 0.0, 13)
        d.e.append(f'<circle cx="400" cy="230" r="34" fill="#22232A" stroke="{WARNING}" stroke-width="2"/>'
                   f'<text x="400" y="242" text-anchor="middle" font-size="26" font-weight="700" fill="{WARNING}">|</text>')
        d.comp(560, 150, 210, 160, "RESULT", "command 2 / file", ["stdin reads the stream", "or > writes it to a file"], 0.3, 13)
        d.flow([(240, 230), (366, 230)], "stdout", "arrA")
        d.flow([(434, 230), (560, 230)], "stdin", "arrG")
        d.pill(400, 340, "| pipes · > writes to file · >> appends", WARNING)
        d.caption("Text streams between commands — each tool reads stdin and writes stdout.")
        d.action_bar(first_cmd)
    elif module == "linux" and any(k in title_all for k in ("grep", "sed", "awk", "regular expression", "pattern matching", "text processing", "bulk file", "log analysis")):
        tool = "grep" if "grep" in title_all else "sed" if "sed" in title_all else "awk" if "awk" in title_all else "regex"
        src = E["paths"][0] if E["paths"] else "/var/log/app.log"
        d.comp(30, 155, 200, 150, "FILE", src.rsplit("/", 1)[-1], [src, "many lines, one stream"], 0.0, 13)
        pats = [p for p in E["all"].split() if any(c in p for c in "[]()^$.*")][:1]
        d.comp(305, 140, 190, 180, "ENGINE", tool, [("pattern: " + pats[0]) if pats else "pattern from the command", "line by line"], 0.2, 13)
        d.comp(570, 155, 200, 150, "RESULT", "output", ["matched / edited lines", "only what fits"], 0.4, 13)
        d.flow([(230, 230), (305, 230)], "every line in", "arrA")
        d.flow([(495, 230), (570, 230)], "fits → out", "arrG")
        d.caption(f"{tool} reads every line, tests the pattern, and keeps only the lines that fit.")
        d.action_bar(first_cmd)
    elif module == "linux" and any(k in title_all for k in ("tcpdump", "packet capture")):
        d.comp(30, 150, 185, 160, "NETWORK", "NIC · eth0", ["every packet passes here"], 0.0, 13)
        d.comp(285, 130, 220, 200, "ENGINE", "tcpdump", [trunc(first_cmd, 34) or "tcpdump -i eth0 port 80"], 0.2, 13)
        d.comp(575, 150, 195, 160, "RESULT", "packet list", ["01 SYN · 02 SYN-ACK", "03 ACK · payload…"], 0.4, 13)
        d.flow([(215, 230), (285, 230)], "mirrors", "arrA")
        d.flow([(505, 230), (575, 230)], "captured", "arrG")
        d.pill(400, 340, "filter first (port/host) — capture everything else is noise", ACCENT)
        d.caption("tcpdump copies packets off the wire — the filter decides which ones you keep.")
        d.action_bar(first_cmd or "sudo tcpdump -i eth0 port 80")
    elif module == "linux" and any(k in title_all for k in ("netstat", "connection", "interface", "ss")):
        d.comp(30, 145, 205, 170, "NETWORK", "host interfaces", ["eth0 · lo", "ip addresses"], 0.0, 13)
        d.comp(300, 125, 235, 210, "ENGINE", "ss / netstat", ["LISTEN · ESTAB · TIME-WAIT", "who talks to whom"], 0.2, 13)
        d.comp(600, 155, 170, 150, "RESULT", "connection table", ["local :22 · :80", "peer addresses"], 0.4, 12)
        d.flow([(235, 230), (300, 230)], "reports", "arrA")
        d.flow([(535, 230), (600, 230)], "rows", "arrG")
        d.caption("ss/netstat is the host's phone bill — every socket, state and peer address.")
        d.action_bar(first_cmd)
    elif module == "linux" and any(k in title_all for k in ("log", "logging")):
        svc = E["service"] if E["service"] not in ("sshd",) else "your services"
        d.comp(30, 155, 190, 150, "PROCESS", "services", [svc + " · cron · apps", "each writes events"], 0.0, 13)
        d.comp(285, 140, 200, 180, "ENGINE", "journald / syslog", ["collects · timestamps", "rotates old logs"], 0.2, 13)
        d.comp(550, 155, 220, 150, "FILE", "/var/log/*.log", ["auth.log · syslog", "app logs you grep"], 0.4, 13)
        d.flow([(220, 230), (285, 230)], "events", "arrA")
        d.flow([(485, 230), (550, 230)], "to files", "arrG")
        d.caption("Services speak, the log system writes it down, grep/awk let you interrogate it.")
        d.action_bar(first_cmd or "sudo journalctl -u " + svc)
    elif module == "linux" and any(k in title_all for k in ("performance", "process")):
        for i, (nm, pct, col) in enumerate([("CPU", 72, WARNING), ("MEMORY", 58, ACCENT), ("DISK I/O", 35, SUCCESS)]):
            x = 35 + i * 255
            d.comp(x, 100, 230, 95, "RESOURCE", nm, [], i * 0.12)
            d.e.append(f'<rect x="{x+16}" y="168" width="198" height="12" rx="6" fill="#34362E"/>'
                       f'<rect x="{x+16}" y="168" width="{int(198*pct/100)}" height="12" rx="6" fill="{col}"/>')
        d.comp(140, 225, 520, 105, "PROCESS", "process table · top / ps", ["PID · %CPU · %MEM · COMMAND", "the loudest process shows itself"], 0.4)
        d.caption("Performance work is triage: find the saturated resource, then its top process.")
        d.action_bar(first_cmd or "top -b -n 1 | head")
    elif module == "linux" and any(k in title_all for k in ("scenario", "configuring a new")):
        d.comp(30, 160, 170, 140, "ACTOR", "client", ["ssh / https in"], 0.0, 13)
        d.zone(240, 95, 330, 240, "Application server", SUCCESS)
        d.comp(258, 135, 294, 80, "SECURITY", "UFW firewall", ["22/tcp ssh · 80/tcp http"], 0.2, 13)
        d.comp(258, 232, 294, 80, "PROCESS", "sshd · web service", ["users + services up"], 0.35, 13)
        d.comp(600, 160, 170, 140, "RESULT", "verify", ["ssh in · curl 200"], 0.5, 13)
        d.flow([(200, 230), (240, 230)], "allowed", "arrW")
        d.flow([(570, 230), (600, 230)], "responds", "arrG")
        d.caption("A working server = users can log in, firewall lets the right traffic in, services answer.")
        d.action_bar(first_cmd)
    elif module == "linux":  # linux filesystem / navigation default
        dirs = [p for p in E["paths"] if p.count("/") <= 2][:4] or ["/home/alex", "/etc", "/var/log", "/tmp"]
        d.zone(30, 90, 440, 255, "File tree · /", SUCCESS)
        for i, pd in enumerate(dirs[:4]):
            d.comp(48, 125 + i * 55, 400, 44, "FILE", pd, [], i * 0.1, 13)
        d.comp(510, 130, 260, 185, "ACTOR", "You (terminal)", [trunc(first_cmd, 30) or "pwd · cd · ls", "prompt shows where you are"], 0.45, 13)
        d.flow([(510, 220), (470, 220)], "pwd/cd/ls", "arrA")
        d.caption("One tree, many branches — pwd tells you where you stand in it.")
        d.action_bar(first_cmd or "pwd && ls -la")

    comps_note = "; ".join(f"{c} {n}" for c, n, _ in d.comps[:5])
    alt = trunc(f"Animated diagram for “{step.get('title','')}” ({lab.get('title','')}): components — {comps_note}. "
                f"Action: {trunc(first_cmd, 60) or 'see the step text'}.", 240)
    return d.render(alt), alt


LAB_STEPS_GLOBAL: list = []


def normalize_img(img: str) -> str:
    if "/labs/" not in str(img):
        return img
    parts = [p for p in PurePosixPath(str(img)).parts if p.strip("/") not in ("", ".")]
    return "/" + "/".join(parts)


def source_readme(raw: str):
    m = re.search(r"Imported from docs/(.+?)/README\.md", raw)
    return (ROOT / "docs" / m.group(1) / "README.md") if m else None


DOC_INDEX = None


def _norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower().replace("`", "")).strip()


ALIASES = {  # lab id -> docs source whose H1 differs from the content title
    "docker-lab-working-with-docker-volumes": "Docker Labs/Docker in Action/Chapter 04/4.4/README.md",
    "linux-lab-the-scenario-configuring-a-new-app": "Linux Labs/Lab 15/README.md",
}


def source_for(raw: str, lab_title: str, lab_id: str = ""):
    """Header provenance first; alias map; fallback: match docs README title."""
    global DOC_INDEX
    if lab_id in ALIASES:
        return ROOT / "docs" / ALIASES[lab_id]
    hdr = source_readme(raw)
    if hdr:
        return hdr
    if DOC_INDEX is None:
        DOC_INDEX = {}
        for base in ("Docker Labs", "Linux Labs", "AWS EKS Labs"):
            for readme in (ROOT / "docs" / base).rglob("README.md"):
                for line in readme.read_text(encoding="utf-8", errors="ignore").splitlines()[:5]:
                    if line.startswith("#"):
                        DOC_INDEX.setdefault(_norm_title(line.lstrip("# ")), readme)
                        break
    return DOC_INDEX.get(_norm_title(lab_title))


def original_assignments(readme: Path, nsteps: int):
    text = readme.read_text(encoding="utf-8", errors="ignore")
    img_dir = readme.parent / "images"
    by_name = {f.name: f for f in img_dir.glob("*") if f.is_file()} if img_dir.exists() else {}
    out = {}
    for seg_i, seg in enumerate(re.split(r"(?m)^## ", text)):
        step_idx = 0 if seg_i == 0 else min(seg_i - 1, nsteps - 1)
        for ref in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", seg):
            f = by_name.get(unquote(Path(ref.split("?")[0]).name))
            if f and f not in out.setdefault(step_idx, []):
                out[step_idx].append(f)
    return out


def process_lab(lab_dir: Path, module: str) -> dict:
    global LAB_STEPS_GLOBAL
    raw = (lab_dir / "lab.yaml").read_text(encoding="utf-8")
    # Dedupe accumulated notes from earlier runs + repair mojibake (§ -> A�?)
    header_lines = [l for l in raw.splitlines() if l.startswith("#")
                    and "Per-step component diagrams by scripts/generate_lab_diagrams.py" not in l]
    header = "\n".join(header_lines).replace("A20.3", "§20.3")
    if "Imported from" not in header:
        header = (f"# Imported from docs/{module} labs via the README importer rules (§20.3), module-grouped as `{module}`.\n"
                  "# Checks are intentionally unwired ([] — author TODO, §20.3) unless already wired in this spec.")
    data = yaml.safe_load(raw)
    lab_id, steps = data["lab"]["id"], data.get("steps") or []
    LAB_STEPS_GLOBAL = steps
    readme = source_for(raw, data["lab"]["title"], lab_id)
    assignments = original_assignments(readme, len(steps)) if readme and readme.exists() else {}
    content_anim = CONTENT / module / lab_id / "images" / "animated"
    public_anim = PUBLIC / module / lab_id / "images" / "animated"
    content_orig = CONTENT / module / lab_id / "images" / "original"
    public_orig = PUBLIC / module / lab_id / "images" / "original"
    for dd in (content_anim, public_anim):
        dd.mkdir(parents=True, exist_ok=True)

    def clean_blocks(blocks):
        kept = []
        for b in blocks:
            img = str((b or {}).get("image") or "")
            if b.get("type") == "diagram" and ("concept-overview" in img or img.endswith("/new.svg") or re.search(r"/animated/step-\d+-", img)):
                continue
            # NOTE: /images/original/ blocks are KEPT — their placement comes from
            # scripts/resequence_lab_images.py (README order), not this generator.
            if "/labs/" in img:
                b = dict(b); b["image"] = normalize_img(img)
            kept.append(b)
        return kept

    made = copied = 0
    for idx, step in enumerate(steps):
        blocks = clean_blocks(step.get("blocks") or [])
        step["blocks"] = blocks
        if not any(b.get("type") == "diagram" and b.get("image") for b in blocks):
            svg, alt = build(data["lab"], step, idx, len(steps), module)
            fname = f"step-{idx+1}-{slugify(step.get('title','step'))}.svg"
            for dd in (content_anim, public_anim):
                (dd / fname).write_text(svg, encoding="utf-8")
            block = {"type": "diagram", "image": f"/labs/{module}/{lab_id}/images/animated/{fname}", "alt": alt}
            # Concept placement: after the step's intro text, before its first
            # command/code block (matches scripts/resequence_lab_images.py).
            pos = next((i for i, b in enumerate(blocks) if b.get("type") in ("command", "code")), None)
            if pos is None:
                pos = 0
                while pos < len(blocks) and blocks[pos].get("type") == "callout":
                    pos += 1
            blocks.insert(pos, block)
            made += 1
        # Copy originals into both trees, but do NOT append blocks here: placement
        # inside the step is owned by scripts/resequence_lab_images.py, which
        # interleaves them at their original README positions.
        for src in assignments.get(idx, []):
            for dd in (content_orig, public_orig):
                dd.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dd / src.name)
            copied += 1
    for tree in (CONTENT, PUBLIC):
        for stale in ("concept-overview.svg", "new.svg"):
            f = tree / module / lab_id / "images" / stale
            if f.exists():
                f.unlink()
    note = "# Per-step component diagrams by scripts/generate_lab_diagrams.py (AWS pattern); originals in images/original/."
    out = (header + "\n" + note + "\n" if header else note + "\n") + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10**9)
    (lab_dir / "lab.yaml").write_text(out, encoding="utf-8")
    return {"lab": lab_id, "steps": len(steps), "diagrams": made, "originals": copied}


def sync_tree(src_root: Path, dst_root: Path) -> int:
    n = 0
    if not src_root.exists():
        return 0
    for f in src_root.rglob("*"):
        if not f.is_file():
            continue
        dst = dst_root / f.relative_to(src_root)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst); n += 1
    return n


def sync_referenced() -> int:
    """Copy referenced /labs/... images that exist only in frontend/public into
    the content tree (older hand-made diagrams). Read-only on yaml: path
    normalisation happens in process_lab.clean_blocks."""
    n = 0
    for lab_yaml in CONTENT.rglob("lab.yaml"):
        data = yaml.safe_load(lab_yaml.read_text(encoding="utf-8"))
        for step in data.get("steps") or []:
            for b in step.get("blocks") or []:
                img = str(b.get("image") or "")
                if "/labs/" not in img:
                    continue
                rel = normalize_img(img).lstrip("/")
                src, dst = ROOT / "frontend" / "public" / rel, ROOT / "content" / rel
                if src.exists() and not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst); n += 1
    return n


def main():
    module = sys.argv[sys.argv.index("--module") + 1] if "--module" in sys.argv else "all"
    modules = [module] if module != "all" else ["docker", "linux"]
    td = to = 0
    for mod in modules:
        for lab_dir in sorted(p for p in (CONTENT / mod).iterdir() if p.is_dir()):
            if not (lab_dir / "lab.yaml").exists():
                continue
            r = process_lab(lab_dir, mod)
            td += r["diagrams"]; to += r["originals"]
            print(f"[{mod}] {r['lab']}: steps={r['steps']} diagrams={r['diagrams']} originals={r['originals']}")
    print("aws animated synced into content/:", sync_tree(PUBLIC / "aws", CONTENT / "aws"))
    print("legacy referenced images synced:", sync_referenced())
    print(f"TOTAL diagrams={td} originals={to}")


if __name__ == "__main__":
    main()
