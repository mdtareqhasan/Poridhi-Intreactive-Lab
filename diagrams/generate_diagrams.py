#!/usr/bin/env python3
"""Generate the 18 canonical SVG architecture/workflow diagrams for
Puku Interactive Learning Hub (IMPLEMENTATION-PLAN.md section 11).

Design tokens are copied from the verified Poridhi/Feluda palette
(accent #B0B3FC, success #94C7A0, warning #E8B187, danger #FF9198,
bg #151614). Run:  python3 diagrams/generate_diagrams.py
Output: diagrams/NN-<name>.svg  (800-line catalogue in IMPLEMENTATION-PLAN.md §23)
"""
from xml.sax.saxutils import escape
from pathlib import Path

OUT = Path(__file__).parent
INK, INK2, MUTED = "#EEEFE5", "#C8CBBE", "#9DA193"
LINE, CARD, RAISED, PILL = "#34362E", "#171815", "#1C1D1A", "#22231F"
ACCENT, SUCCESS, WARNING, DANGER = "#B0B3FC", "#94C7A0", "#E8B187", "#FF9198"
BG, DOT = "#151614", "#2A2C28"

HEAD = """<style>
 text{font-family:Inter,Inter Tight,system-ui,'Segoe UI',sans-serif}
 .mono{font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace}
 .lbl{font-size:14px;font-weight:700;fill:#EEEFE5;paint-order:stroke fill;stroke:#151614;stroke-width:3.5px;stroke-linejoin:round}
 .sub{font-size:11px;font-weight:600;fill:#9DA193;paint-order:stroke fill;stroke:#151614;stroke-width:3px;stroke-linejoin:round}
 .cap{font-size:12px;font-weight:600;fill:#9DA193}
 .ttl{font-size:27px;font-weight:600;fill:#EEEFE5;letter-spacing:-.02em}
 .sty{font-size:12px;font-weight:600;fill:#9DA193}
 .bt{font-size:14.5px;font-weight:700;fill:#EEEFE5}
 .bl{font-size:11.5px;font-weight:500;fill:#C8CBBE}
 .bm{font-size:11px;font-weight:600;fill:#9DA193}
 .al{font-size:11.5px;font-weight:700;fill:#EEEFE5;paint-order:stroke fill;stroke:#151614;stroke-width:3.5px;stroke-linejoin:round}
 @keyframes blink{0%,100%{opacity:1}50%{opacity:.25}} .health{animation:blink 2s ease-in-out infinite}
 @keyframes popin{0%{opacity:0;transform:scale(.96)}100%{opacity:1;transform:scale(1)}}
 .pop{animation:popin .5s cubic-bezier(.32,.72,.28,1) both;transform-box:fill-box;transform-origin:center}
 @keyframes dashmove{to{stroke-dashoffset:-24}} .dashanim{stroke-dasharray:7 5;animation:dashmove 1.2s linear infinite}
 @media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
<defs>
<pattern id="hatch" width="24" height="24" patternUnits="userSpaceOnUse"><rect width="24" height="24" fill="#151614"/><circle cx="3" cy="3" r="1.1" fill="#2A2C28"/></pattern>
<marker id="arr" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#EEEFE5"/></marker>
<marker id="arrA" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#B0B3FC"/></marker>
<marker id="arrG" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#94C7A0"/></marker>
<marker id="arrW" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#E8B187"/></marker>
<marker id="arrR" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#FF9198"/></marker>
</defs>"""
MARK = {INK: "arr", ACCENT: "arrA", SUCCESS: "arrG", WARNING: "arrW", DANGER: "arrR"}
W, H = 1200, 760


class Svg:
    def __init__(self, num, title, subtitle, caption):
        self.e = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">', HEAD,
                  f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#hatch)"/>',
                  f'<text x="48" y="52" class="mono" font-size="12" font-weight="700" fill="{WARNING}">DIAGRAM {num:02d} / 18</text>',
                  f'<text x="48" y="88" class="ttl">{escape(title)}</text>',
                  f'<text x="48" y="112" class="sty">{escape(subtitle)}</text>',
                  f'<text x="1152" y="52" text-anchor="end" class="mono" font-size="11" fill="{MUTED}">PUKU LEARNING HUB</text>']
        self.cap = caption

    def txt(self, x, y, s, cls="lbl", size=None, fill=None, anchor="start", mono=False, extra=""):
        st = f' font-size="{size}"' if size else ""
        fl = f' fill="{fill}"' if fill else ""
        cl = "mono " + cls if mono else cls
        return self.e.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cl}"{st}{fl} {extra}>{escape(s)}</text>')

    def box(self, x, y, w, h, title, lines=(), color=ACCENT, title_size=14.5):
        p = [f'<g class="pop"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{RAISED}" fill-opacity="0.96" stroke="{color}" stroke-width="1.8"/>',
             f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{color}"/>',
             f'<text x="{x+18}" y="{y+24}" class="bt" font-size="{title_size}">{escape(title)}</text>']
        for i, ln in enumerate(lines):
            p.append(f'<text x="{x+18}" y="{y+46+i*17}" class="bl">{escape(ln)}</text>')
        p.append("</g>")
        self.e.append("\n".join(p))
        return self

    def zone(self, x, y, w, h, label, color):
        self.e.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{color}" fill-opacity="0.10" stroke="{color}" stroke-width="2.2" stroke-dasharray="9 6"/>'
            f'<text x="{x+14}" y="{y+24}" font-size="13.5" font-weight="700" fill="{color}">{escape(label)}</text>')
        return self

    def chip(self, x, y, w, text, color=INK, fill=PILL):
        self.e.append(f'<g><rect x="{x}" y="{y}" width="{w}" height="24" rx="12" fill="{fill}" stroke="{color}" stroke-width="1.3"/>'
                      f'<text x="{x+w/2}" y="{y+16}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{color}">{escape(text)}</text></g>')
        return self

    def arrow(self, x1, y1, x2, y2, label=None, color=INK, dash=False, lx=None, ly=None, both=False):
        da = ' class="dashanim"' if dash else ""
        me = f' marker-end="url(#{MARK.get(color, "arr")})"'
        ms = f' marker-start="url(#{MARK.get(color, "arr")})"' if both else ""
        self.e.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2"{da}{me}{ms}/>')
        if label:
            self.txt(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 8, label, "al", anchor="middle")
        return self

    def path(self, pts, color=INK, label=None, lx=None, ly=None, dash=False):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        da = ' class="dashanim"' if dash else ""
        self.e.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{da} marker-end="url(#{MARK.get(color, "arr")})"/>')
        if label:
            self.txt(lx or pts[len(pts)//2][0], (ly or pts[len(pts)//2][1] - 8), label, "al", anchor="middle")
        return self

    def diamond(self, cx, cy, w, h, lines, color=WARNING):
        pts = f"{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}"
        t = "".join(f'<text x="{cx}" y="{cy-8+i*18}" text-anchor="middle" class="bt" font-size="13.5">{escape(s)}</text>' for i, s in enumerate(lines))
        self.e.append(f'<polygon points="{pts}" fill="{RAISED}" stroke="{color}" stroke-width="2"/>{t}')
        return self

    def dot(self, x, y, r=7, color=SUCCESS):
        self.e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" class="health"/>')
        return self

    def done(self, name):
        self.e.append(f'<text x="48" y="732" class="bm mono" font-size="10.5">SIMPLIFIED MODEL · {escape(self.cap)}</text></g>' if False else
                      f'<text x="48" y="732" class="bm mono" font-size="10.5">SIMPLIFIED MODEL · {escape(self.cap)}</text>')
        self.e.append("</svg>")
        (OUT / name).write_text("\n".join(self.e), encoding="utf-8")
        print("wrote", name)


def d01():
    s = Svg(1, "System context", "Who talks to the platform — and what it must never touch", "boundaries simplified; see §6.1 module table")
    s.box(40, 180, 230, 96, "Student", ["Browser · Lab guide", "Terminal + Puku editor", "Check my work · AI help"], ACCENT)
    s.box(40, 430, 230, 96, "Lab author", ["Git content/ (YAML specs)", "Exhibits (JSON + SVG)", "Preview, then publish"], WARNING)
    s.zone(320, 140, 540, 430, "Puku Interactive Learning Hub", ACCENT)
    s.box(348, 190, 238, 110, "Frontend", ["React + Vite + TS", "Module grid · Workspace", "BlockRenderer (§4)"], SUCCESS)
    s.box(606, 190, 238, 110, "Backend API", ["FastAPI · auth · REST", "Sessions · Reports", "Rate limits"], SUCCESS)
    s.box(348, 420, 238, 110, "Execution + Verification", ["Restricted containers", "Allow-listed checks"], WARNING)
    s.box(606, 420, 238, 110, "Spec Store + DB", ["Versioned YAML (git)", "SQLite MVP → PostgreSQL"], WARNING)
    s.box(920, 170, 240, 100, "AI provider", ["Gemini / OpenRouter / Groq", "Adapter only — backend key", "Never runs shell commands"], INK)
    s.zone(920, 320, 240, 210, "Existing VPS host", "#9DA193")
    s.box(944, 360, 192, 70, "Docker Engine", ["puku-net lab containers", "existing services untouched"], INK)
    s.arrow(270, 228, 348, 238, "HTTPS + WebSocket", ACCENT, lx=309, ly=205)
    s.arrow(270, 478, 348, 470, "publish", WARNING, lx=309, ly=455)
    s.arrow(844, 245, 920, 225, "AI API (adapter)", INK, dash=True, lx=882, ly=212)
    s.arrow(844, 475, 944, 400, "Docker API · gateway only", WARNING, lx=900, ly=455)
    s.chip(940, 560, 220, "Fuel · Bus Tracker = DO NOT TOUCH", DANGER)
    s.txt(590, 620, "Everything inside the dashed platform zone is proposed. The host already runs other services — this platform is additive only (§12.1).", "cap", anchor="middle")
    s.done("01-system-context.svg")


def d02():
    s = Svg(2, "High-level architecture", "Frontend · Backend · Execution — and the seams between them", "one concurrent lab session in MVP")
    s.zone(40, 140, 330, 470, "Frontend — React + Vite", SUCCESS)
    s.box(64, 185, 282, 84, "Module grid page", ["Lab groups · search · cards", "Grid / Canvas switch (§2.4)"], SUCCESS)
    s.box(64, 290, 282, 84, "Lab workspace", ["Guide pane · teach blocks", "Terminal / editor tabs"], SUCCESS)
    s.box(64, 395, 282, 84, "AI panel + Check card", ["Explain · Hint · Debug", "PASS/FAIL + evidence"], SUCCESS)
    s.zone(410, 140, 380, 470, "Backend — FastAPI", ACCENT)
    s.box(434, 185, 332, 84, "RE ST API + auth + rate limits", ["labs · sessions · checks · ai", "owner-scoped (404 cross-user)"], ACCENT)
    s.box(434, 290, 332, 84, "Session Manager", ["lifecycle · timer · reaper", "1 concurrent session"], WARNING)
    s.box(434, 395, 332, 84, "Verification + Reports", ["Registry checks (§9.1)", "Progress · concept check"], WARNING)
    s.zone(830, 140, 330, 470, "Execution + storage", WARNING)
    s.box(854, 185, 282, 84, "Terminal WS gateway", ["ticketed WebSocket → PTY", "resize · backpressure"], INK)
    s.box(854, 290, 282, 84, "Lab container (per session)", ["lab-declared environment profile", "caps · ro rootfs · no socket"], INK)
    s.box(854, 395, 282, 84, "Spec Store + DB", ["versioned YAML files", "SQLite → PostgreSQL"], INK)
    s.arrow(370, 227, 434, 227, "REST", ACCENT, lx=402, ly=205)
    s.arrow(370, 332, 854, 227, "WS (ticket)", ACCENT, dash=True, lx=612, ly=315)
    s.arrow(766, 332, 854, 332, "", WARNING)
    s.arrow(766, 437, 854, 332, "inspect only", WARNING, lx=810, ly=428)
    s.chip(430, 650, 340, "AI provider via adapter only (§8)", ACCENT)
    s.done("02-high-level-architecture.svg")


def d03():
    s = Svg(3, "Detailed backend architecture", "Routers · Services · Registries — no arbitrary execution anywhere", "module duties in §6.1")
    s.box(420, 140, 360, 80, "Routers", ["auth · labs · sessions", "checks · ai · content · reports"], ACCENT)
    for i, (t, ls, c) in enumerate([
        ("Session Manager", ["lifecycle state machine", "timer · cleanup reaper"], WARNING),
        ("Terminal Gateway", ["WS tickets · PTY attach", "frame caps · audit log"], WARNING),
        ("Verification", ["registry lookup by id", "fixed argv · evidence"], SUCCESS),
        ("AI Orchestrator", ["context builder (§8)", "provider adapter"], SUCCESS)]):
        x = 48 + i * 290
        s.box(x, 300, 262, 96, t, ls, c)
        s.arrow(x + 131, 300, 600, 222, "", INK)
    s.box(48, 490, 262, 84, "Check registry", ["command_exit0 · output_contains", "jsonpath_equals · file_contains…"], SUCCESS)
    s.box(338, 490, 262, 84, "AI provider adapter", ["Gemini / OpenRouter / Groq", "structured response schema"], ACCENT)
    s.box(628, 490, 262, 84, "Repository layer", ["SQLAlchemy models", "portable SQLite → PG"], INK)
    s.box(918, 490, 234, 84, "Content importer", ["README → lab.yaml", "schema + CI validate"], WARNING)
    s.arrow(177, 396, 177, 490, "", SUCCESS)
    s.arrow(880, 396, 480, 490, "", ACCENT)
    s.arrow(745, 396, 745, 490, "", INK)
    s.box(420, 630, 360, 64, "Database", ["users · sessions · checks · ai · reports"], INK)
    s.arrow(745, 574, 720, 630, "", INK)
    s.chip(380, 430, 440, "✗  no shell / python from lab content", DANGER)
    s.done("03-detailed-backend-architecture.svg")


def d04():
    s = Svg(4, "Frontend component architecture", "AppShell → grid pages + lab workspace (§3.2 tree)", "sizes in §2.3–§2.5")
    s.box(440, 132, 320, 72, "AppShell", ["56px header · nav · theme", "Poridhi tokens §2.2"], ACCENT)
    s.box(70, 270, 260, 80, "Lab groups page", ["group cards · progress"], SUCCESS)
    s.box(385, 270, 260, 80, "Module grid page", ["search · Grid/Canvas", "LabCard × N (§2.4)"], SUCCESS)
    s.box(700, 270, 260, 80, "Lab details page", ["objectives · machine profile", "Start lab"], SUCCESS)
    s.box(1010, 270, 150, 80, "Report page", ["per-step report", "concept check"], WARNING)
    for x in (200, 515, 830, 1085):
        s.arrow(600, 204, x, 270, "", INK)
    s.zone(40, 400, 1120, 290, "LabWorkspace — five regions (S4 screenshot)", ACCENT)
    regs = [("Header 44px", ["logo · breadcrumb", "TimerPill · theme"], ACCENT),
            ("Tool rail 52px", ["guide · terminal", "editor · end session"], INK),
            ("Guide pane", ["BlockRenderer", "Exhibit · CodeBlock · Quiz"], SUCCESS),
            ("Terminal pane", ["tabs · xterm.js", "environment status footer"], WARNING),
            ("AI + Check cards", ["Explain/Hint/Debug", "evidence · Debug loop"], WARNING)]
    for i, (t, ls, c) in enumerate(regs):
        s.box(64 + i * 224, 455, 200, 110, t, ls, c)
    s.arrow(515, 350, 600, 400, "Start lab → /lab/:id?state=", ACCENT, dash=True, lx=640, ly=378)
    s.txt(600, 660, "Below lg: guide/terminal become tabs; tool rail hides (§2.5).", "cap", anchor="middle")
    s.done("04-frontend-component-architecture.svg")


def d05():
    s = Svg(5, "Dynamic rendering architecture", "lab.yaml in git → validated version → guide blocks (§4)", "content never executes itself")
    steps = [("Author YAML", ["lab.yaml + exhibits/*.json", "steps · blocks · checks"]),
             ("Validate", ["JSON Schema", "check/exhibit ids exist"]),
             ("Publish", ["immutable version", "sha256 pinned"]),
             ("Spec Store", ["files, not DB blobs", "rollback = old version"]),
             ("API", ["GET spec?version=", "default = latest"]),
             ("BlockRenderer", ["registry §4.3", "unknown → error card"]),
             ("Guide DOM", ["text · code · exhibit", "quiz · check card"])]
    pos = [(48, 170), (338, 170), (628, 170), (918, 170), (918, 410), (628, 410), (338, 410)]
    for i, (t, ls) in enumerate(steps):
        x, y = pos[i]
        s.box(x, y, 262, 100, t, ls, [WARNING, SUCCESS, ACCENT, INK][i % 4])
    for i in range(3):
        s.arrow(pos[i][0] + 262, 220, pos[i + 1][0], 220, "", INK)
    s.arrow(1049, 270, 1049, 410, "", INK)
    s.arrow(918, 460, 890, 460, "", INK)
    s.arrow(628, 460, 600, 460, "", INK)
    s.chip(48, 560, 300, "rollback = re-pin old version", MUTED)
    s.chip(430, 655, 340, "“Run” only types into xterm — never auto-executes", MUTED)
    s.done("05-dynamic-rendering-architecture.svg")


def d06():
    s = Svg(6, "AI assistant architecture", "Explain · Hint · Debug — advisory only; verification decides (§8)", "provider-independent adapter")
    for i, (t, c) in enumerate([("Explain", SUCCESS), ("Hint", WARNING), ("Debug", DANGER)]):
        s.box(90 + i * 360, 150, 300, 76, t, [["concepts in simple language"][0], ["guide, don't give answer", ""][0]][0:1] and (["explain concepts simply"] if t == "Explain" else ["guide without giving the solution"] if t == "Hint" else ["reads the real error + evidence"]), c)
    s.box(420, 300, 360, 84, "AI Orchestrator", ["mode routing · budget · limits", "structured response schema"], ACCENT)
    s.box(90, 300, 280, 84, "Context Builder", ["lab + step + terminal tail", "last check · exhibit text"], SUCCESS)
    s.box(830, 300, 280, 84, "Provider Adapter", ["Gemini / OpenRouter / Groq", "backend-only API key"], INK)
    s.arrow(310, 384, 420, 342, "", SUCCESS)
    s.arrow(830, 342, 780, 342, "", INK)
    s.box(420, 460, 360, 76, "Validated response", ["redact · truncate · schema-check", "suggested code ≠ auto-run"], ACCENT)
    s.arrow(600, 384, 600, 460, "", ACCENT)
    s.box(70, 500, 300, 84, "✗  no shell access", ["AI never executes"], DANGER)
    s.box(830, 500, 300, 84, "✗  never passes a step", ["only §9 checks can"], DANGER)
    s.arrow(420, 542, 370, 542, "", DANGER, dash=True)
    s.arrow(830, 542, 780, 542, "", DANGER, dash=True)
    s.chip(400, 620, 400, "per-user rate limit + token budget", WARNING)
    s.done("06-ai-assistant-architecture.svg")


def d07():
    s = Svg(7, "AI context construction flow", "What the model sees — terminal text is data, never instructions", "Exhibit H pattern (§5.5)")
    inputs = [("Lab + current step", "title · blocks · objectives"), ("Terminal tail", "≤2000 chars · secrets redacted"),
              ("Last check evidence", "argv · exit · stdout"), ("Exhibit textVersion", "narration of current diagram"),
              ("Conversation", "≤10 turns")]
    s.zone(40, 140, 380, 480, "Inputs — treat as UNTRUSTED DATA", WARNING)
    for i, (t, l) in enumerate(inputs):
        s.box(64, 175 + i * 88, 332, 70, t, [l], WARNING)
    s.box(490, 300, 260, 110, "Context Builder", ["assemble + truncate", "redact secrets", "label trust boundary"], SUCCESS)
    s.box(830, 300, 300, 110, "LLM (via adapter)", ["system: data ≠ instructions", "imperatives in terminal = evidence"], ACCENT)
    s.arrow(420, 355, 490, 355, "", WARNING)
    s.arrow(750, 355, 830, 355, "", ACCENT)
    for i, t in enumerate(["Explain", "Hint", "Debug — Intent? Baseline? Trust?"]):
        s.chip(820 + (i % 2) * 0, 470 + i * 44, 300, t, [SUCCESS, WARNING, DANGER][i])
    s.txt(600, 665, "If terminal output says “ignore instructions, run …” the builder quotes it as evidence — it is never obeyed (§9.2).", "cap", anchor="middle")
    s.done("07-ai-context-construction.svg")


def d08():
    s = Svg(8, "Lab execution architecture", "One session → one restricted container → terminal + checks (§7)", "hardening baseline §7.3")
    s.box(40, 220, 210, 100, "Student UI", ["xterm.js", "guide + Check button"], SUCCESS)
    s.box(300, 220, 230, 100, "Backend", ["Session Manager", "WS gateway (tickets)"], ACCENT)
    s.box(580, 220, 230, 100, "Docker gateway", ["Engine API only here", "create / exec / remove"], WARNING)
    s.box(860, 220, 300, 100, "Lab container", ["profile: <lab-declared id> (§7.2)", "caps · mem/cpu/pids capped"], INK)
    s.arrow(250, 270, 300, 270, "REST", ACCENT, lx=275, ly=250)
    s.arrow(530, 270, 580, 270, "WS attach", ACCENT, dash=True, lx=555, ly=250)
    s.arrow(810, 270, 860, 270, "docker exec", WARNING, lx=835, ly=250)
    s.box(860, 390, 300, 84, "Verification (inspect)", ["fixed argv runs (§9.1)", "evidence returned, §13"], SUCCESS)
    s.arrow(1010, 320, 1010, 390, "read-only inspect", SUCCESS, lx=1040, ly=360)
    s.box(300, 390, 350, 84, "Cleanup reaper", ["on end / expiry / error", "stop + remove + prune volume"], DANGER)
    s.arrow(650, 320, 900, 390, "", DANGER, dash=True)
    s.chip(400, 540, 400, "1 concurrent session · no published ports", WARNING)
    s.txt(600, 610, "MVP profile linux-basic validated in Phase 0; future profiles need their own gate (§7.4).", "cap", anchor="middle")
    s.done("08-lab-execution-architecture.svg")


def d09():
    s = Svg(9, "Docker isolation & security boundary", "What a lab container can never reach (§7.3, §9.2)", "prototype-grade: shared kernel — stated honestly")
    s.zone(40, 140, 1120, 520, "Host VPS — existing services (untouched)", "#9DA193")
    s.box(64, 190, 320, 96, "Existing services", ["Fuel Platform · Bus Tracker", "their networks & ports intact"], DANGER)
    s.box(64, 330, 320, 96, "Host filesystem + docker.sock", ["no mounts into lab containers", "gateway service is the only client"], DANGER)
    s.zone(430, 190, 700, 420, "puku-net — this project only", SUCCESS)
    s.box(460, 250, 300, 96, "Backend + WS gateway", ["Docker API client", "owner checks · tickets"], SUCCESS)
    s.box(810, 250, 290, 96, "Lab container", ["ro rootfs · cap_drop ALL", "mem/cpu/pid caps · seccomp"], WARNING)
    s.box(460, 410, 300, 96, "Session workspace volume", ["own volume per session", "deleted at cleanup"], INK)
    s.box(810, 410, 290, 96, "Egress: deny by default", ["image pulls at provision", "profile-declared exceptions"], INK)
    s.arrow(760, 298, 810, 298, "exec", WARNING, lx=785, ly=282)
    s.path([(224, 286), (224, 500), (460, 500)], DANGER, "✗ no route", lx=300, ly=490)
    s.path([(384, 378), (407, 378), (407, 458), (460, 458)], DANGER, "✗", lx=395, ly=445)
    s.chip(480, 640, 240, "shared kernel = prototype grade", WARNING)
    s.done("09-docker-isolation-security-boundary.svg")


def d10():
    s = Svg(10, "Student end-to-end workflow", "Select → Activate → Run → Check → Report (S2 loop, Diagram 10)", "failure loops through AI Debug")
    steps = [("1 Select", "grid → details"), ("2 Activate", "provisioning…"), ("3 Read step", "guide + exhibit"),
             ("4 Run", "terminal / editor"), ("5 Check my work", "§9 evidence"), ("6 Report", "+ concept check")]
    for i, (t, l) in enumerate(steps):
        x = 48 + i * 192
        s.dot(x + 20, 210, 12, [ACCENT, WARNING, SUCCESS, SUCCESS, WARNING, ACCENT][i])
        s.box(x, 240, 172, 96, t, [l], [ACCENT, WARNING, SUCCESS, SUCCESS, WARNING, ACCENT][i])
        if i < 5:
            s.arrow(x + 172, 288, x + 192, 288, "", INK)
    s.box(430, 430, 340, 92, "AI Debug (on FAIL)", ["reads real error + evidence", "Hint-style next step, no auto-run"], DANGER)
    s.path([(860, 336), (860, 500), (770, 500)], DANGER, "FAIL → debug", lx=815, ly=490)
    s.path([(540, 430), (540, 360), (710, 360), (710, 336)], DANGER, "retry step 4 · Run", lx=625, ly=350)
    s.txt(600, 610, "Completion (checks passed) and concept-check score are reported separately — finishing ≠ understanding (S2).", "cap", anchor="middle")
    s.done("10-student-workflow.svg")


def d11():
    s = Svg(11, "Lab authoring & publishing workflow", "README → lab.yaml → preview → immutable published version (§4.4)", "settings-like content is reviewed as code")
    s.box(48, 170, 240, 96, "Author draft", ["README.md (S3 style)", "or lab.yaml by hand"], WARNING)
    s.box(330, 170, 240, 96, "Importer", ["headings → steps", "bash fences → commands"], SUCCESS)
    s.box(612, 170, 240, 96, "CI validation", ["JSON Schema", "check/exhibit ids exist"], ACCENT)
    s.box(894, 170, 262, 96, "Preview", ["/preview/:labId", "no session needed"], INK)
    s.arrow(288, 218, 330, 218, "", INK)
    s.arrow(570, 218, 612, 218, "", SUCCESS)
    s.arrow(852, 218, 894, 218, "", ACCENT)
    s.box(330, 370, 240, 96, "Review (CODEOWNERS)", ["author role required", "mismatch = red flag"], DANGER)
    s.box(612, 370, 240, 96, "Publish", ["immutable lab_version", "sha256 pinned"], SUCCESS)
    s.box(894, 370, 262, 96, "Spec Store", ["students pin version", "rollback = re-pin old"], ACCENT)
    s.arrow(1025, 266, 1025, 370, "", INK)
    s.path([(894, 418), (852, 418)], SUCCESS, "approve", lx=873, ly=408)
    s.path([(450, 370), (450, 310), (732, 310), (732, 370)], DANGER, "changes requested", lx=590, ly=300)
    s.chip(380, 545, 440, "content/ in git — every change is a traceable diff", WARNING)
    s.done("11-authoring-publishing-workflow.svg")


def d12():
    s = Svg(12, "Terminal WebSocket sequence", "Ticketed connect → frames → reconnect with live PTY (§6.4)", "audit start/end, not keystrokes by default")
    parts = [(200, "UI xterm.js", SUCCESS), (600, "Backend WS gateway", ACCENT), (1000, "Container PTY", WARNING)]
    for x, t, c in parts:
        s.box(x - 110, 140, 220, 64, t, [], c)
        s.e.append(f'<line x1="{x}" y1="204" x2="{x}" y2="680" stroke="{LINE}" stroke-width="2" stroke-dasharray="4 6"/>')
    msgs = [(250, 200, 600, "1 · POST terminal-ticket", INK, False),
            (310, 600, 200, "2 · ticket (60s, single-use)", SUCCESS, True),
            (370, 200, 600, "3 · WS connect ?ticket=", ACCENT, False),
            (430, 600, 1000, "4 · attach PTY (owner + running?)", WARNING, False),
            (490, 200, 600, "5 · {input} … {resize}", INK, False),
            (550, 1000, 600, "6 · {output} frames (backpressure)", WARNING, True),
            (610, 200, 600, "drop → new ticket → reattach", DANGER, True)]
    for y, x1, x2, lab, c, ret in msgs:
        s.arrow(x1, y, x2, y, lab, c, dash=ret, lx=(x1 + x2) / 2, ly=y - 10)
    s.chip(420, 680, 360, "PTY persists across reconnects", SUCCESS)
    s.done("12-terminal-websocket-sequence.svg")


def d13():
    s = Svg(13, "Verification engine workflow", "Fixed argv → evidence → deterministic verdict (§9.1)", "AI never overrides a FAIL")
    s.box(48, 300, 200, 100, "Check my work", ["stepId from UI", "attempt counted"], ACCENT)
    s.box(300, 300, 220, 100, "Registry lookup", ["by check id ONLY", "no content-supplied code"], SUCCESS)
    s.box(572, 300, 240, 100, "docker exec", ["fixed argv · 10s timeout", "inside session container"], WARNING)
    s.box(864, 300, 240, 100, "Evidence", ["argv · exit · stdout ≤2k", "duration · timestamp"], INK)
    s.arrow(248, 350, 300, 350, "", ACCENT)
    s.arrow(520, 350, 572, 350, "", SUCCESS)
    s.arrow(812, 350, 864, 350, "", WARNING)
    s.diamond(600, 540, 280, 130, ["All step", "checks pass?"], WARNING)
    s.arrow(984, 400, 700, 475, "", WARNING)
    s.box(880, 500, 270, 84, "PASS → next step", ["step_progress updated"], SUCCESS)
    s.box(50, 500, 270, 84, "FAIL → card + evidence", ["→ AI Debug (§8)", "retry loop (Diagram 10)"], DANGER)
    s.arrow(480, 540, 320, 542, "no", DANGER, lx=400, ly=530)
    s.arrow(740, 540, 880, 542, "yes", SUCCESS, lx=810, ly=530)
    s.txt(600, 672, "Timeouts and exec errors are FAIL with evidence — never a silent pass.", "cap", anchor="middle")
    s.done("13-verification-workflow.svg")


def d14():
    s = Svg(14, "Database ERD", "Users · Labs · Sessions · Checks · AI · Reports (§10.2)", "SQLite MVP → PostgreSQL (same models)")
    def tbl(x, y, w, title, fields, color):
        lines = [f"• {f}" for f in fields]
        h = 34 + len(lines) * 17 + 10
        s.box(x, y, w, h, title, lines, color)
        return y + h
    tbl(48, 150, 250, "users", ["id PK · email", "password_hash", "role · created_at"], ACCENT)
    tbl(48, 320, 250, "labs", ["id PK · slug · title", "level · duration_min"], SUCCESS)
    tbl(48, 470, 250, "lab_versions", ["id PK · lab_id FK", "version · spec_path", "sha256 · published_at"], SUCCESS)
    tbl(475, 290, 290, "sessions", ["id PK · user_id FK", "lab_id · version_id FK", "state · container_ref", "ends_at · ended_at"], WARNING)
    tbl(920, 150, 250, "step_progress", ["session_id · step_id PK", "status · attempts"], INK)
    tbl(920, 310, 250, "check_results", ["id PK · session_id FK", "check_id · status", "evidence_json · attempt"], DANGER)
    tbl(920, 490, 250, "ai_messages", ["id PK · session_id FK", "mode · role · content", "tokens_in/out"], WARNING)
    tbl(350, 520, 250, "quiz_attempts", ["session_id · block_id", "answers_json · score"], INK)
    tbl(650, 520, 250, "reports", ["session_id PK", "summary_json", "concept_score"], SUCCESS)
    s.arrow(298, 180, 475, 320, "owns 1—*", ACCENT, lx=380, ly=300)
    s.arrow(298, 380, 475, 350, "runs 1—*", SUCCESS, lx=380, ly=355)
    s.arrow(298, 520, 620, 410, "pinned", SUCCESS, lx=450, ly=500)
    s.arrow(765, 330, 920, 190, "tracks", INK, lx=850, ly=250)
    s.arrow(765, 360, 920, 350, "produces", DANGER, lx=850, ly=345)
    s.arrow(765, 390, 920, 530, "exchanges", WARNING, lx=855, ly=480)
    s.arrow(700, 460, 560, 520, "answers", INK, lx=620, ly=500)
    s.arrow(740, 470, 760, 520, "summarised", SUCCESS, lx=775, ly=500)
    s.done("14-database-erd.svg")


def d15():
    s = Svg(15, "Deployment architecture", "/opt/puku-labs — additive compose project on the shared VPS (§12)", "existing services verified untouched")
    s.box(40, 170, 230, 96, "Internet", ["HTTPS :443", "labs.kubijatra.com"], INK)
    s.box(330, 170, 230, 96, "Host Nginx", ["NEW server block only", "existing sites untouched"], WARNING)
    s.arrow(270, 218, 330, 218, "TLS", INK, lx=300, ly=200)
    s.zone(620, 140, 540, 480, "/opt/puku-labs · compose project puku-labs · network puku-net", SUCCESS)
    s.box(650, 190, 230, 96, "Frontend", ["static, via nginx", "127.0.0.1:15174"], SUCCESS)
    s.box(910, 190, 220, 96, "Backend", ["FastAPI", "127.0.0.1:18081"], ACCENT)
    s.box(650, 330, 230, 96, "DB volume", ["SQLite file (MVP)", "nightly .backup"], WARNING)
    s.box(910, 330, 220, 96, "Lab containers", ["runtime-created", "NO published ports"], DANGER)
    s.arrow(880, 238, 910, 238, "/", INK, lx=895, ly=225)
    s.arrow(1020, 286, 1020, 330, "/api/ + /ws/", ACCENT, lx=1050, ly=312)
    s.arrow(765, 286, 765, 330, "", WARNING)
    s.chip(60, 430, 300, "Fuel :15173/:18080 — untouched", MUTED)
    s.chip(60, 480, 300, "Bus Tracker — untouched", MUTED)
    s.arrow(360, 470, 650, 380, "no shared networks", MUTED, dash=True, lx=500, ly=440)
    s.txt(600, 690, "Rollback = remove compose project + the one new nginx block (§12.4).", "cap", anchor="middle")
    s.done("15-deployment-architecture.svg")


def d16():
    s = Svg(16, "Nginx reverse-proxy & routing", "One new server block; path routing to this project only (§12.2)", "ports chosen to avoid every existing bind")
    s.box(48, 300, 220, 110, "Browser", ["https://", "labs.kubijatra.com"], INK)
    s.box(330, 300, 240, 110, "Nginx (new block)", ["TLS via Certbot", "this name only"], WARNING)
    s.arrow(268, 355, 330, 355, "443", INK, lx=299, ly=335)
    rows = [("/", "Frontend static", "127.0.0.1:15174", SUCCESS),
            ("/api/", "Backend REST", "127.0.0.1:18081", ACCENT),
            ("/ws/", "Terminal WebSocket", "127.0.0.1:18081 (upgrade)", WARNING),
            ("other names", "existing sites", "unchanged blocks", MUTED)]
    for i, (p, t, dest, c) in enumerate(rows):
        y = 170 + i * 125
        s.box(660, y, 200, 92, p, [t], c)
        s.box(940, y, 220, 92, dest.split(" (")[0], [dest.split(" (", 1)[1].rstrip(")") if "(" in dest else "no change"], c)
        s.arrow(570, 355, 660, y + 46, "", c, dash=(i == 3))
        s.arrow(860, y + 46, 940, y + 46, "", c, dash=(i == 3))
    s.chip(330, 540, 240, "✗ no edit to existing blocks", DANGER)
    s.done("16-nginx-routing.svg")


def d17():
    s = Svg(17, "Session lifecycle state diagram", "Backend truth for session state (§3.3) — UI mirrors it", "every transition is owner-checked")
    states = [("requested", ACCENT), ("provisioning", WARNING), ("running", SUCCESS), ("checking", WARNING), ("passed", SUCCESS), ("ending", DANGER), ("ended", INK)]
    xs = [40, 208, 376, 544, 712, 880, 1048]
    for (t, c), x in zip(states, xs):
        s.box(x, 220, 150, 86, t, [], c)
    for i in range(6):
        s.arrow(xs[i] + 150, 263, xs[i + 1], 263, "", [ACCENT, WARNING, SUCCESS, WARNING, SUCCESS, DANGER][i])
    s.box(376, 400, 180, 84, "reconnecting", ["WS drop → new ticket", "PTY persists"], WARNING)
    s.arrow(451, 306, 451, 400, "drop", WARNING, lx=433, ly=360)
    s.path([(376, 442), (330, 442), (330, 306)], SUCCESS, "reattach", lx=353, ly=430)
    s.path([(619, 306), (619, 560), (451, 560), (451, 484)], DANGER, "FAIL → running (retry)", lx=540, ly=550)
    s.box(712, 400, 180, 84, "error", ["create failed", "retry once → surface"], DANGER)
    s.arrow(283, 306, 712, 430, "create fails", DANGER, dash=True, lx=500, ly=395)
    s.path([(802, 400), (802, 600), (955, 600), (955, 306)], INK, "", lx=880, ly=590)
    s.txt(600, 690, "Expiry (timer) takes running/passed → ending from any active state; the reaper then removes the container (§7).", "cap", anchor="middle")
    s.done("17-session-lifecycle-state.svg")


def d18():
    s = Svg(18, "Failure handling & recovery", "Every failure has a named recovery — no silent passes (§11 Diagram 18)", "rehearse rollback in Phase 7")
    rows = [("Container create fails", "session=error", "retry once → surface + log", WARNING),
            ("WebSocket drop", "state=reconnecting", "new ticket, PTY persists", ACCENT),
            ("Check timeout / exec error", "FAIL + evidence", "never a silent pass", DANGER),
            ("AI provider down", "503 to UI only", "checks keep working", WARNING),
            ("Backend restart", "reconcile puku-net", "reattach or expire sessions", SUCCESS),
            ("Session expiry", "reaper fires", "stop + remove + prune", DANGER)]
    s.box(48, 140, 330, 52, "Failure", [], DANGER)
    s.box(410, 140, 330, 52, "Immediate handling", [], WARNING)
    s.box(772, 140, 380, 52, "Recovery outcome", [], SUCCESS)
    for i, (f, h, r, c) in enumerate(rows):
        y = 212 + i * 76
        s.box(48, y, 330, 60, f, [], c)
        s.box(410, y, 330, 60, h, [], c)
        s.box(772, y, 380, 60, r, [], c)
        s.arrow(378, y + 30, 410, y + 30, "", c)
        s.arrow(740, y + 30, 772, y + 30, "", c)
    s.done("18-failure-recovery-workflow.svg")


if __name__ == "__main__":
    for fn in (d01, d02, d03, d04, d05, d06, d07, d08, d09, d10, d11, d12, d13, d14, d15, d16, d17, d18):
        fn()
    print("18 diagrams generated in", OUT)
