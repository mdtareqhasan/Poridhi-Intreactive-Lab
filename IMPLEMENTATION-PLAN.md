# Puku Interactive Learning Hub — Complete Implementation Plan

> **Purpose of this file:** One self-contained, implementation-ready blueprint. Any AI model (or engineer)
> starting from zero should be able to implement the MVP by following this file top-to-bottom, in phase order,
> without needing any other context. Sections marked **[VERIFY]** must be re-checked before coding that phase.
> Sections marked **[ASSUMPTION]** are decisions made here — change them only by writing an ADR (§19).
>
> **Source prompt:** `puku-interactive-learning-hub-implementation-plan-prompt.md` (same folder) — this plan
> fulfils §1–§15 of that prompt **plus** the frontend-design and SVG-exhibit requirements below.
> **Read order for an implementing model:** §0 → §2 (design) → §5 (SVG) → §13 (phases) → the phase section you are on.

---

## 0. Source analysis — what was verified, and where it came from

Every design fact in §2/§5 was extracted from the live sources below on 2026-12-23 (HTML + compiled CSS of the
two Poridhi pages, the GitHub README + SVG asset, the Feluda article HTML/CSS, the local prompt file, and the
local *Design Proposal* PDF). Do not invent replacement values; if a value is not listed here, derive it from the
token table in §2.2.

| # | Source | What was taken from it |
|---|--------|------------------------|
| S1 | `puku-interactive-learning-hub-implementation-plan-prompt.md` (local) | VPS constraints, architecture scope, 18 mandatory diagrams, dynamic-rendering / AI / verification / security / deployment / testing / roadmap requirements. |
| S2 | `Poridhi Interactive Labs × Puku — Design Proposal.pdf` (local) | Product flow **Select → Activate → Follow guide → Run → Check my work → Report + concept check**; EXISTS vs NEW vs LATER feature split; Lab Agent runs *allow-listed checks only*; completion tracked separately from concept check; instructor analytics = later. |
| S3 | `github.com/mdtareqhasan/poridhi-lab/.../01-create-and-execute-commands-in-a-pod-excalidraw` | Lab content (Pod house concept, imperative vs declarative, `kubectl get pod`, `kubectl exec`), **7 animated SVG diagrams**, and the "component edition" rule: exact library shapes (server front-panel, NGINX badge, Pod/Kubernetes icons, developer figure) on the dark Poridhi theme. |
| S4 | `poridhi-gray.vercel.app/lab/create-and-execute-commands-in-a-pod` (screenshot + live HTML/CSS) | **Lab Workspace** frontend design: 44 px header, 52 px tool rail, split guide/terminal panes, timer pill, progress strip, code-block anatomy, figure frame, footer status strip, and the 19 named workspace states (§3.3). |
| S5 | `poridhi-gray.vercel.app/app/lab-groups/poridhi-lab-test/test-labs?state=grid` (live HTML/CSS) | **Lab Grid / module page** design: 56 px app header, breadcrumb + mono chip + progress bar + machine-time meta, search + Grid/Canvas switch, lab-card anatomy (110 px banner, spotlight hover, stats row, Details/Start buttons), and grid states L03–L03.12. |
| S6 | `feluda.puku.sh/blog/edr-guards-the-laptop` (article + CSS) | **Documentation/exhibit concept**: long-form article with interactive **Exhibits A–H** (stepper: Play/Back/Next, per-step narration, "what each witness sees" panels, simplified-model caption, sr-only text version), and the 3-check model **Intent / Baseline / Trust boundary** — adapted in §5, §8, §9. Same colour palette family as Poridhi (§2.2). |
| S7 | `92e5d46d-f7d4-4d4f-bde9-2ada109fba02.webp` + `75e6dbdd-04e9-4444-bcb2-3fdaa59a04ba.webp` (provided screenshots, workspace root) | **Puku-branded production references**: (a) Lab Groups grid — logo+wordmark card banners, MODULES sidebar, violet "Start lab" buttons; (b) Lab workspace — **three-column** layout with docked **Puku AI Assistant** right panel and per-step **Verification Status** card in the guide. Embeds + deltas vs S4/S5 in §2.7. |

**Hard rules carried into this plan from S1:** do not touch existing VPS services/ports/nginx/Docker networks;
prototype = **one lightweight concurrent lab session**; platform itself must **not** run Kubernetes or multiple
VMs on that VPS; no arbitrary shell/Python execution from uploaded lab content; AI never has unrestricted
shell and is never the verification authority.

## 0B. Governing scope — technology-independent platform, Linux-first MVP **[SUPERSEDES conflicting examples below]**

> Owner clarification (2026-12-23). Where any later section uses Kubernetes/Pod material as an example, read it
> as *example lab content only* — never as a core-platform or MVP assumption. If this section conflicts with an
> example elsewhere, this section wins and the example is to be read/genericised accordingly.

1. **The product is a technology-independent Interactive Learning Hub**, not a Kubernetes platform. Lab
   categories are open-ended (today: Linux, Docker, Kubernetes, Networking, Cloud/DevOps; any future technical
   subject). `lab.category` in §4.2 is a free-form slug validated only by pattern — never a closed enum of
   technologies, and adding a category must not require core redesign.
2. **The Dynamic Content Rendering Engine (§4) is reusable across all categories** and is strictly separate
   from environment execution: `/preview/:labId` renders a versioned spec with no session, container, or
   terminal, and rendering never executes anything in content (a `command` block's Run button only types
   text into an already-running session's terminal).
3. **No Kubernetes (or any single-technology) assumptions in the core** — frontend routes/components, backend
   modules/routes, content schema, verification engine, or AI context builder. Core contracts speak only in
   abstract terms: lab spec + blocks, step, check id, session, *environment profile id*. Technology specifics
   live only in (a) lab content under `content/labs/<category>/<lab-id>/`, (b) server-side environment-profile
   definitions (§7.2), and (c) registered check implementations (§9.1). Display strings such as the terminal
   footer (§2.4) come from the session/profile, never hardcoded technology text.
4. **Every lab declares its environment through a configurable profile:** the spec carries only
   `environment.profile: <id>` referencing the server-side profile registry. The image, toolchain, resource
   limits, network policy, and readiness probe are defined server-side per profile — not in trusted lab
   content — so the same lab keeps working if a profile's implementation changes. Not every lab needs Docker
   or Kubernetes; a profile may equally be a plain restricted shell container.
5. **MVP is one beginner-level Linux lab, end-to-end** (files, directories, navigation, inspection —
   §4.2/§4.5), because of the VPS resource limits in §12.3. The Linux lab is the demo/E2E lab for Phases 2–6.
6. **Docker and Kubernetes labs are post-MVP**, each admitted only after its own execution/isolation
   feasibility gate passes for its profile (§7.4 successor gate, recorded as an ADR). The existing Pod lab
   documentation/exhibits (S3, §5.4) are retained as reference/example content for that later work — migrated
   only then, through the same generic renderer, schema, and check/AI contracts.
7. **Extensibility test:** adding a new category = new content folder + (only if genuinely needed) a new
   server-side profile entry and/or new registered generic check types. No frontend, schema, verification, or
   AI-context changes. §14 includes a renderer fixture in a second, fictional category to prove this.

---

## 0A. Interface & diagrams — visual gallery (read this first)

> Moved to the top of the file per owner request. Everything visual lives here: the two interface reference
> screenshots (§0A.1) and all 18 system/architecture/workflow SVG diagrams (§0A.2). The analysis stays in its
> original numbered sections further down (§2.7 interface deltas, §11 diagram sources + Mermaid twins, §23 catalogue)
> — this gallery changes no numbering. **Colour key (all diagrams):** accent `#B0B3FC` = platform/frontend ·
> success `#94C7A0` = backend/healthy · warning `#E8B187` = caution/provisioning · danger `#FF9198` = forbidden/failure.

### 0A.1 Interface — reference screenshots (S7, full analysis in §2.7)

These two provided screenshots are **design targets alongside S4/S5**. Where they differ from the poridhi-gray
build (see deltas), follow S7 for layout/anatomy and keep §2.2 tokens unless §18.8 is resolved the other way.

![Reference S7a — Lab Groups grid: header with running-lab pill and 1,240 XP, search + Grid/Canvas, five lab cards (Linux, Docker, Kubernetes, Linux File Permissions, CI/CD) with logo wordmark banners and violet Start lab buttons, MODULES sidebar](92e5d46d-f7d4-4d4f-bde9-2ada109fba02.webp)

*S7a — Lab Groups (module) page. Copy exactly: Puku header (Home / Lab groups active / Progress / Leaderboard;
right cluster = running-lab pill `Lab 04 · 1h 12m [Back]`, search, bell, avatar + `1,240 XP`, theme icons);
title `Lab Groups` + subtitle `Choose a lab and start your hands-on learning journey.`; meta
`5 labs — 1 of 5 labs — 180h of 240h machine time left`; search (right) + Grid/Canvas segmented control;
card grid 4-across + MODULES sidebar card (`Puku Lab - Test labs · 0/5 completed`). **Card banner delta vs S5:**
brand **logo + wordmark** centred (Tux `LINUX`, whale `DOCKER`, wheel `KUBERNETES`, cube `LINUX`, `CI/CD`) instead
of mono text only — banner asset per lab = `{logo.svg, wordmark}` in content (§4). Cards shown: Lab 01 Linux
(Beginner, `01 · NEXT`), Lab 02 Docker (Beginner), Lab 03 Kubernetes Pod Management (Intermediate), Lab 04 Linux
File Permissions (Beginner), Lab 05 CI/CD (Intermediate); stats `Lab time 40h / Left 40h / Launches 0/20`;
actions Details + **Start lab**. **Brand-variant delta:** S7 buttons/active states are violet-gradient purple,
not the gray build's periwinkle `#B0B3FC` — see §18.8 decision.*

![Reference S7b — Lab workspace three columns: Lab guide with Pod-house exhibit and Verification Status card, Terminal with kubectl get nodes and kubectl get pods, docked Puku AI Assistant panel with Explain Hint Debug tabs and chat](75e6dbdd-04e9-4444-bcb2-3fdaa59a04ba.webp)

*S7b — Lab workspace (`?state=ready/terminal`). Copy exactly: **three columns** — Lab guide | Terminal |
**Puku AI Assistant (docked right panel)**. Header: Puku logo, breadcrumb
`Puku Lab · Kubernetes / Creating and Executing Commands in a Kubernetes Pod`, right = timer pill `1h 53m left`,
theme icon, `● VM running · 10.0.6.21` pill. Guide pane: `0/3 Not started` progress, H1/H2 prose, Pod-house
exhibit with container chips (`nginx · container :80`, `sidecar · container logs`), shared-resource chips
(`network: localhost` / `storage: shared` / `lifecycle: together`) and caption
`Pod = house · containers = rooms · a visitor only ever reaches the Pod.`; then
`Step 1: Verify cluster nodes with kubectl` + **Verification Status card** anatomy (§2.4 amendment):
`Verification Status: [Not Started] · ● In Progress · ● Verification Passed · [Verify]` over an
`Objectives & Commands` block (`kubectl get nodes`). Terminal: `kubectl get nodes`
(controlplane/node01 Ready, v1.31.4) then `kubectl get pods`; footer `ubuntu 22.04 · kubeadm v1.31.4 · 2 nodes` — S7 reference furniture only; in the product the footer is the session's server-provided profile label (§0B.3/§7.2), e.g. `ubuntu 22.04 · linux-basic` for the MVP profile.
AI panel: header `Puku AI Assistant` + close ×; tabs **Explain (active) / Hint / Debug**; Puku AI greeting bubble;
student bubble `Explain what kubectl get nodes does.`; AI answer referencing live cluster state (controlplane +
node01 running); suggestion chips (`How to create a Pod?`, `What is a container?`, …); bottom input
`Ask Puku AI…` + send. The AI greeting's “based on your current step” confirms §8 context scoping.*

### 0A.2 Diagrams — system design, architecture & workflows (18 SVGs, generator in §11/§23)

`python diagrams/generate_diagrams.py` regenerates every file below — never hand-edit an SVG (§23).

**Diagram 1 · System context** — `diagrams/01-system-context.svg`

![Diagram 1 — System context](diagrams/01-system-context.svg)

**Diagram 2 · High-level architecture** — `diagrams/02-high-level-architecture.svg`

![Diagram 2 — High-level architecture](diagrams/02-high-level-architecture.svg)

**Diagram 3 · Detailed backend architecture** — `diagrams/03-detailed-backend-architecture.svg`

![Diagram 3 — Detailed backend architecture](diagrams/03-detailed-backend-architecture.svg)

**Diagram 4 · Frontend component architecture** — `diagrams/04-frontend-component-architecture.svg`

![Diagram 4 — Frontend component architecture](diagrams/04-frontend-component-architecture.svg)

**Diagram 5 · Dynamic rendering architecture** — `diagrams/05-dynamic-rendering-architecture.svg`

![Diagram 5 — Dynamic rendering architecture](diagrams/05-dynamic-rendering-architecture.svg)

**Diagram 6 · AI assistant architecture** — `diagrams/06-ai-assistant-architecture.svg`

![Diagram 6 — AI assistant architecture](diagrams/06-ai-assistant-architecture.svg)

**Diagram 7 · AI context construction flow** — `diagrams/07-ai-context-construction.svg`

![Diagram 7 — AI context construction flow](diagrams/07-ai-context-construction.svg)

**Diagram 8 · Lab execution architecture** — `diagrams/08-lab-execution-architecture.svg`

![Diagram 8 — Lab execution architecture](diagrams/08-lab-execution-architecture.svg)

**Diagram 9 · Docker isolation & security boundary** — `diagrams/09-docker-isolation-security-boundary.svg`

![Diagram 9 — Docker isolation and security boundary](diagrams/09-docker-isolation-security-boundary.svg)

**Diagram 10 · Student end-to-end workflow** — `diagrams/10-student-workflow.svg`

![Diagram 10 — Student end-to-end workflow](diagrams/10-student-workflow.svg)

**Diagram 11 · Authoring & publishing workflow** — `diagrams/11-authoring-publishing-workflow.svg`

![Diagram 11 — Lab authoring and publishing workflow](diagrams/11-authoring-publishing-workflow.svg)

**Diagram 12 · Terminal WebSocket sequence** — `diagrams/12-terminal-websocket-sequence.svg`

![Diagram 12 — Terminal WebSocket sequence](diagrams/12-terminal-websocket-sequence.svg)

**Diagram 13 · Verification engine workflow** — `diagrams/13-verification-workflow.svg`

![Diagram 13 — Verification engine workflow](diagrams/13-verification-workflow.svg)

**Diagram 14 · Database ERD** — `diagrams/14-database-erd.svg`

![Diagram 14 — Database ERD](diagrams/14-database-erd.svg)

**Diagram 15 · Deployment architecture** — `diagrams/15-deployment-architecture.svg`

![Diagram 15 — Deployment architecture](diagrams/15-deployment-architecture.svg)

**Diagram 16 · Nginx reverse-proxy routing** — `diagrams/16-nginx-routing.svg`

![Diagram 16 — Nginx reverse-proxy routing](diagrams/16-nginx-routing.svg)

**Diagram 17 · Session lifecycle states** — `diagrams/17-session-lifecycle-state.svg`

![Diagram 17 — Session lifecycle states](diagrams/17-session-lifecycle-state.svg)

**Diagram 18 · Failure handling & recovery** — `diagrams/18-failure-recovery-workflow.svg`

![Diagram 18 — Failure handling and recovery](diagrams/18-failure-recovery-workflow.svg)

---

## 1. Product overview, scope, MVP boundary

### 1.1 What the product is

An AI-powered interactive learning platform (S2 flow):

1. Student selects a lab from the module grid (S5).
2. Student activates a fresh, isolated lab machine/session.
3. Student follows the **Lab guide** (left pane) and runs commands in the browser **Terminal** or **Puku editor** (S4).
4. Student presses **Check my work**; the Verification Engine inspects the *real* lab state and returns evidence (PASS/FAIL per check).
5. On failure: **AI Debug** reads the real error + last check evidence → student retries (loop to 3).
6. On completion: **Lab Report** (per-step attempts/time) + separate **Concept check** quiz. Completion ≠ understanding (S2).

### 1.2 Scope table (settles EXISTS / NEW / LATER from S2 + S1)

| Capability | MVP (this plan, Phases 0–7) | Post-MVP |
|---|---|---|
| Module lab grid (S5 design) | ✅ | Canvas view, exam/retake states |
| Lab workspace: guide + terminal + editor tabs (S4) | ✅ Terminal; Puku editor = file view/edit MVP, full editor later | Cloud tray, databases, IAM token panels |
| Dynamic content rendering from versioned YAML lab specs (§4) — technology-independent, all categories | ✅ | Visual authoring UI |
| One sample lab fully specified: **beginner Linux lab** (files/directories/navigation, §4.2) — the MVP demo/E2E lab (§0B.5) | ✅ | Docker lab, then Kubernetes Pod lab (S3), each after its profile gate (§7.4) |
| Per-session restricted lab environment via environment profiles (§7) — MVP profile: `linux-basic` only | ✅ 1 concurrent session | Additional profiles (Docker/Kubernetes/…), multiple concurrent, AWS sandbox accounts (S2) |
| Verification engine, allow-listed generic checks (§9) | ✅ Linux-lab check set | Further registered check types/packs per category |
| AI assistant Explain / Hint / Debug (§8) — abstract context only (§0B.3) | ✅ via provider adapter | MCP server for Puku agent (S2), streaming |
| Progress tracking + Lab Report + concept check | ✅ report; concept check = quiz component | Instructor analytics dashboard (S2 "later") |
| Interactive SVG exhibits in guide + docs (§5) | ✅ Exhibit component + Linux-lab exhibits | 7 Pod exhibits migrated (S3, §5.4) with the post-MVP Kubernetes lab; auto-generated exhibits from JSON (§5.6) |
| Auth | **[ASSUMPTION]** demo/local accounts behind an `AuthProvider` interface; real Poridhi SSO is post-MVP (never invent an undocumented Poridhi integration — S1 §15.4) | Real Poridhi/Puku auth |

### 1.3 Personas

Student · Lab author (writes YAML spec + exhibit JSON) · Instructor (later: analytics) · Admin/operator (VPS).

---

## 2. Frontend design system — recreate the Poridhi look exactly

Stack decision (S1 §4, kept): **React + TypeScript + Vite, xterm.js, Tailwind-style utility tokens below.**
The reference sites are Next.js, but the *visual system* (tokens, sizes, anatomy) is what must match — implement
it in Vite; do not introduce Next.js for the prototype. **[ASSUMPTION]**

Licensing note: Feluda uses fonts named *Matter* (sans) and *TX*; Poridhi uses *Inter / Inter Tight* (sans) and
*TX-02* (mono). Do **not** copy proprietary font files. Use Inter + Inter Tight (open) for sans/display and
TX-02 if lawfully available, else fall back to JetBrains Mono / ui-monospace for mono. Colours and layout below
are the contract; font *names* are replaceable. **[VERIFY licence before shipping any font file]**

### 2.1 Design principles visible in S4/S5/S6 (apply everywhere)

- Dark-first, warm-neutral greys (slightly green-tinted), **accent is a soft periwinkle** `#B0B3FC`, success mint,
  warning peach, danger soft red. No pure black/white surfaces except text extremes.
- **Sharp corners:** app radius **2 px**, controls 4 px, figures 6 px, SVG nested zones 14 px. No pill-only UI
  except status dots/pills and SVG chips.
- Hairline borders (`--c-line`), subtle top sheen + 180 px grain texture on cards (S4 CSS `--sheen`, `--grain`),
  dot-grid backdrop on empty/404 states (`radial-gradient(var(--c-dot) 1px, transparent 1px); size 24px`).
- Motion: `--ease-out-soft: cubic-bezier(.22,1,.36,1)`, 150–300 ms; entrance = fade + `translateY(6–14px)`;
  cards reveal with spotlight following the cursor (radial accent 9% at `--mx/--my`).
- Mono font for numbers, timers, code, meta labels (`tabular-nums`). Uppercase micro-labels are
  11 px mono, `letter-spacing:.1em` (Feluda status bar, S6).
- Accessibility is part of the look: `:focus-visible{outline:2px solid accent; offset:2px}`, `::selection`
  accent bg, skip-link, `prefers-reduced-motion` kill-switch, sr-only text equivalents for every diagram (§5.5).

### 2.2 Colour tokens (exact — from S4/S5 compiled CSS `:root,[data-theme=dark]` and `[data-theme=light]`)

Dark (default):

```css
--c-frame:#080907;  --c-window:#0f100e; --c-card:#171815;  --c-raised:#1c1d1a; --c-pill:#22231f;
--c-terminal:#0b0c0a; --c-page:#151614; --c-line:#24261f;  --c-line-soft:#1c1e19; --c-line-strong:#34362e;
--c-field:#686b60;  --c-ink:#eeeee5;   --c-ink-2:#c8cbbe; --c-ink-3:#9da193;  --c-ink-4:#8d9084;
--c-accent:#b0b3fc; --c-accent-hover:#9ea2f7; --c-on-accent:#242449; --c-accent-text:#b0b3fc; --c-accent-tint:#1a1a2b;
--c-success:#94c7a0; --c-success-tint:#162019; --c-success-line:#2f4a36; --c-on-success:#10200f;
--c-warning:#e8b187; --c-warning-tint:#2b1e16; --c-on-warning:#3a1e08;
--c-danger:#ff9198;  --c-danger-tint:#2b1619;  --c-danger-line:#4a2a2d;  --c-on-danger:#3a0e14;
--c-overlay:#0009;   --c-shadow:#00000080;     --c-dot:#eeeee512;
--sheen:linear-gradient(180deg,#ffffff06,transparent 46%);
```

Light (must implement too — theme toggle exists in S4/S5 headers):

```css
--c-frame:#ecece6; --c-window:#f7f7f3; --c-card:#ffffff; --c-raised:#f0f0eb; --c-pill:#e7e7e0;
--c-terminal:#efefea; --c-page:#f7f7f3; --c-line:#e2e3dc; --c-line-soft:#e8e8e2; --c-line-strong:#cfd0c7;
--c-field:#85887d; --c-ink:#16170f; --c-ink-2:#3a3c33; --c-ink-3:#575a50; --c-ink-4:#5f6257;
--c-accent:#4f54c9; --c-accent-hover:#4347b8; --c-on-accent:#ffffff; --c-accent-text:#4347b8; --c-accent-tint:#e9e9fc;
--c-success:#1e6b36; --c-success-tint:#e3f1e6; --c-success-line:#d6eadb; --c-on-success:#ffffff;
--c-warning:#8a4a0e; --c-warning-tint:#faebda; --c-on-warning:#ffffff;
--c-danger:#b0202f; --c-danger-tint:#fbe5e7; --c-danger-line:#efc0c5; --c-on-danger:#ffffff;
```

Theme persistence key `poridhi-theme` = `light|dark`, default from `prefers-color-scheme`, set on
`<html data-theme>` before paint (inline blocking script in S4) — replicate exactly to avoid flash.
Meta theme-color: dark `#080907`, light `#ecece6`. Page outer frame = `frame` colour with 12 px padding on
`md+` and inner window rounded 2 px (S5 app shell); lab workspace is full-height `h-dvh` frame (S4).

Feluda (S6) shares the palette (`--color-accent:#b0b3fc; --color-bg:#151614; --color-text:#eeeee5;
--color-muted:#9da193; --color-success:#94c7a0; --color-warning:#e8b187; --color-danger:#ff9198;
--color-border:#34362e; --color-panel:#1c1d1a`) — **one token set serves both Poridhi UI and Feluda-style docs.**

### 2.3 Typography (exact sizes from S4/S5)

| Role | Size/line | Weight | Antecedent |
|---|---|---|---|
| Lab page `<h1>` | 24/30 → 28/34 (sm) | 600, tracking −0.02em | S4 guide |
| Module page `<h1>` | 26/32 → 32/38 (sm) | 500, tracking −0.025em | S5 grid |
| Guide `<h2>` (with bottom border, hover `#`) | 19/24 | 600 | S4 |
| Guide `<h3>` | 16/22 | 600 | S4 |
| Guide body / list | 14/23 body, 14/22 list | 400, `ink-2`, strong = `ink` 600 | S4 |
| Inline code | mono 13px | `accent` colour (dark) | S4 |
| Code block body | mono 13/20 | `ink` on `terminal` bg | S4 |
| UI nav/button text | 13/16 | 400–500 | S4/S5 |
| Micro/meta mono | 11/14, numbers `tabular-nums` | 400 | S4/S5/S6 |
| Feluda article H1 (docs only) | clamp(40px,5vw,72px)/0.98 | 600, tracking −0.045em, max ~16ch | S6 |
| Feluda prose width | max 720px, article max 1440px, side padding 20/48/96px | — | S6 |

### 2.4 Component anatomy (implement these as shared components, pixel-level)

**App header (grid pages, 56 px, sticky, `bg-window/90` + backdrop-blur, bottom border `line-soft`):**
logo 86×14 → nav items (15 px lucide icon + 13 px label; active = `raised` bg rounded 4 px): Home, Lab groups,
Progress, Leaderboard → right cluster: running-lab pill (`success-tint`, pulsing dot, “Lab 04 · 1h 12m”, `Back`
chip), search icon, streak (flame icon, warning colour + mono count), coins (circle icon + mono `1,240`),
theme toggle, bell with accent count badge, avatar (initials, accent bg, `on-accent` text). Mobile: hamburger.

**Lab workspace header (44 px, `terminal` bg, bottom border):** Poridhi logo 96×16 → divider → breadcrumb
13 px (`Poridhi Lab · Test labs / <Lab title>`, truncated on mobile) → right: **timer pill** (border `line`,
`card` bg, stopwatch icon in success colour, mono `1h53m left`, progress bar 60 px mobile/90 px desktop, h 3px,
fill success; near expiry → warning pulse animation) + theme radiogroup (sun/moon 26 px buttons in a bordered
`card` pill, active = `line-strong` bg).

**Tool rail (52 px, `terminal` bg, right border, `lg` screens only):** 40 px icon buttons, tooltip labels on
hover (xl): guide toggle (panel icon), load balancer, **Terminal (active: accent-tint bg + accent icon, filled)**,
Puku editor (gradient “P” mark: `#0718D2 → #D08BFF → #A4ABFF`), cloud tray; bottom: End session (power icon,
danger border/tint on hover).

**Lab guide pane:** header 44 px (`Lab guide` + file icon; right: **Expand** button with expand icon) →
progress strip 40 px (mono `0/3`, status text `Not started`, step ticks: bars w-24/32 h-4px rounded-2px `line` bg,
accent fill % = step progress, hover raises to `line-strong`) → scrollable prose column (max content padding
16/32 px, top 24/28 px) rendering §4 blocks. **Code block:** container border `line` rounded-2px hover
`line-strong`; header strip `card` bg: language mono 11px `ink-3` left, **Run** (▶ 9px + label, “Type this
command into the terminal”) and **Copy** mono 11px buttons right; body `terminal` bg padding 12px, horizontal
scroll, `data-lenis-prevent` scroll containment. **Figure:** rounded-6px border `line`, bg `#151614`, SVG
`w-full h-auto` (§5). **Verification Status card (S7b, per step, in guide):** bordered card containing a status row —
`Verification Status:` + current-status chip (`Not Started` | `In Progress` | `Verification Passed`, with
coloured dot) + **Verify** button (accent/violet, right) — followed by an `Objectives & Commands` sub-block
listing that step's commands as copyable command rows (icon-button right). This card **is** the §9 CheckCard
(`workspace/CheckCard.tsx`, §20.1): Verify → POST checks → chip/dot states update from evidence.
**Puku AI Assistant panel (S7b):** docked third column on xl (overlay sheet below xl) — header `Puku AI
Assistant` + close; segmented tabs Explain/Hint/Debug (active = accent tint); chat column (AI bubbles with
gradient Puku mark, student bubbles right-aligned `raised`); suggestion chips under the last AI message
(contextual follow-ups, §8); pinned bottom input `Ask Puku AI…` + send button. **Callout/blockquote:** left-border style using warning tint (step-2 `ContainerCreating`
note in S3/S4).

**Terminal pane:** tab strip (tabs: green dot + `Terminal`, Puku editor mark + `Puku editor`, `+` new tab;
right-aligned status: green dot + `VM running · 10.0.6.21` — product wording/IP come from the session object,
e.g. `environment running`, never a hardcoded technology/machine string, §0B.3) → xterm surface (`terminal`
bg) → footer strip (border-top: left = session's profile display label from the server, e.g. `ubuntu 22.04 ·
linux-basic` in MVP, right `Lab time counts only while the environment runs`).

**Lab card (grid, S5):** `card` bg, border `line` rounded-2px, hover: border `line-strong` + shadow
`0 16px 40px −20px black/80` + cursor spotlight (radial accent 9%, 320px). Banner h-110px `window` bg with
bottom-centre accent radial; centre wordmark mono bold 40px tracking −0.04em (e.g. `gemini`), hover scale 1.06;
top-left mono accent `01 · NEXT`, top-right mono `ink-3` `120 min`. Body p-16px: title 15/21 medium hover→accent;
level chip (border success/40, success text, 11px, rounded 4px); stats row (border-top: Lab time / Left /
Launches, mono 12px values); actions row h-32px: **Details** (outline) + **Start lab** (accent solid only for
NEXT lab, `btn-sheen`, `on-accent` text; others outline). Grid: 1 col → sm:2 → xl:3 → 3xl:4, gap 20px.
Entrance: opacity 0→1 + translateY(14px), staggered. **S7 production deltas (follow §2.7/S7a):** banner centre =
lab **logo + wordmark** (asset per lab in content, §4), a right-hand **MODULES sidebar card**
(`<group name> · <done>/<total> completed`) sits beside the grid on xl, and the running-lab pill shows
`<lab> · 1h 12m [Back]`; avatar cluster shows `1,240 XP`.

**Module header (S5):** back arrow (accent, hover slide-left) → breadcrumbs 13px → mono chip (`test`, 18px bold)
+ H1 → meta row: `5 labs`, progress bar 120/160px h-4px accent fill + `1 of 5 labs`, machine-time
(alarm icon success + `186h of 240h machine time left`, separated by border-l). Right: search labs input
(h-32px w-300px lg, `card`, search icon turns accent on focus-within + ring) + **Grid/Canvas segmented control**
(border `card` pill p-2px, active = `line-strong` bg).

**Buttons/inputs general:** h-32px, rounded-4px, 13px; primary = accent bg + `on-accent` + sheen sweep on hover;
secondary = border `line` + `card` bg hover `raised`/`line-strong`; focus ring
`0 0 0 3px rgb(176 179 252 / .1)` (dark). Toasts: sandboxed bottom-right card 372px (S4 notifications region).

### 2.5 Responsive breakpoints (from S4/S5 classes)

`sm` 640 · `md` 768 · `lg` 1024 (tool rail + split panes appear; guide collapses to tabs below) · `xl` 1280
(tooltips, 3-col grid) · `2xl` 1536 · `3xl` 1920 (4-col grid). Below `lg`: workspace = single pane with
Guide/Terminal tab switch (mobile bottom bar reserve 80px); below `sm`: workspace header hides breadcrumb
middle, timer bar shrinks to 60px, theme toggle hidden in lab header.

### 2.6 Iconography

Lucide-style 1.8–2px stroke icons at 13–18px (S5). Puku mark: the gradient “P” path (§2.4 tool rail — reuse the
SVG path/gradient verbatim as a component). Poridhi logos are image assets — **[ASSUMPTION]** ship local copies
provided by the team; never hot-link production assets in the prototype.

---

### 2.7 Reference screenshots (S7 — Puku-branded production build)

> The two S7 screenshots are rendered at the **top of this file in §0A.1** (interface gallery), per owner
> request — they are not duplicated here. Apply these S7 deltas on top of §2.2–§2.6:
>
> - **S7a Lab Groups:** card banner = lab **logo + wordmark** asset (not mono text only); MODULES sidebar card
>   beside the grid; running-lab pill `Lab 04 · 1h 12m [Back]`; avatar shows `1,240 XP`.
> - **S7b Workspace:** **three columns** — guide | terminal | docked **Puku AI Assistant** (Explain/Hint/Debug
>   tabs, suggestion chips, `Ask Puku AI…` input); per-step **Verification Status** card in the guide
>   (`Not Started / In Progress / Verification Passed` + Verify button + Objectives & Commands), see amended §2.4.
> - **Brand-variant warning:** S7 accent actions are violet-gradient; §2.2 tokens (periwinkle `#B0B3FC`) remain
>   canonical until §18.8 is decided (ADR-006).
## 3. Frontend architecture

### 3.1 Routes (match S4/S5 URL shapes)

```
/app/lab-groups                                  → Lab groups list
/app/lab-groups/:group/:module?state=grid|in-progress|…   → Module page (lab grid, S5)
/app/labs/:labId                                 → Lab details (card “Details” target)
/lab/:labId?state=locked|ready|activating|terminal|…     → Lab workspace (S4)
/lab/:labId/report                               → Lab report + concept check (S2 step 5)
/preview/:labId                                  → Author preview of a YAML spec (§4.4, no session needed)
```

### 3.2 Component tree (workspace)

```
LabWorkspace
├─ WorkspaceHeader        (logo, breadcrumb, TimerPill, ThemeToggle)
├─ ToolRail               (GuideToggle, LoadBalancerBtn, TerminalBtn, PukuEditorBtn, CloudTrayBtn, EndSessionBtn)
├─ GuidePane              (GuideHeader[Expand], StepProgressStrip, GuideScroll → BlockRenderer)
│   └─ BlockRenderer      (§4.3 registry: Text, Heading, CodeBlock[Run/Copy], DiagramFigure→Exhibit, Callout, Table, Quiz, CheckCard)
├─ RightPane
│   ├─ PaneTabs           (Terminal | Puku editor | +, VM status)
│   ├─ TerminalPane       (xterm.js ↔ WebSocket gateway, §6.4)
│   ├─ EditorPane         (Puku editor placeholder/files — post-MVP depth)
│   └─ PaneFooter         (machine spec text)
├─ AiAssistantPanel       (Explain/Hint/Debug tabs, §8) — docked RIGHT column on xl (S7b), overlay sheet below xl
├─ CheckResultCard        (per-check PASS/FAIL + evidence, §9) — appears in guide pane at the step + toast
└─ StateSwitcherOverlay   (dev-only, mirrors S4/S5 ?state= switcher for visual QA §12)
```

Grid side: `AppShell` (header §2.4) → `ModulePage` (breadcrumb, search, Grid/Canvas switch, `LabCard[]`,
`MachineTimeMeta`) → `LabDetailsPage`.

### 3.3 State machines to implement (enumerate, don’t improvise)

Workspace states observed in S4 (19): `locked, ready, activating, terminal, new-tab, cloud-console,
editor-files, editor-ai, expose, preview, cloud-tray, databases, machine, iam-token, session-ending,
reconnecting, check-failed, passed, end-session`. MVP must fully build: locked, ready, activating, terminal,
check-failed, passed, reconnecting, session-ending, end-session; the remainder render their pane chrome with
“post-MVP” placeholder content (§1.2) so screenshots stay comparable.
Grid states (S5): `grid, not-started, in-progress, lab-running, lab-preview, check-failed, checkpoint-ready,
retake-wait, final-ready, module-complete, group-complete, no-plan, collapsed`.
Session lifecycle (backend truth, §11 Diagram 17): `requested → provisioning → running ⇄ reconnecting →
checking → passed|failed → ending → ended|expired|error`.

### 3.4 Frontend data rules

- The guide is **data-driven**: the frontend never hard-codes lab text. It fetches a versioned lab spec (§4)
  and renders blocks through the registry. A command in content is **never auto-executed**; “Run” only types
  it into the xterm instance (and only when a session is `running`).
- Timer: server-authoritative `endsAt`; pill shows remaining + bar; at <10% remaining switch to warning pulse.
- All API/WS contracts in §10.3. Optimistic UI only for check-button pending state.

---

## 4. Dynamic content rendering (lab spec system)

### 4.1 Storage & versioning

Lab specs live as **YAML files in git** (authoring workflow Diagram 11): `content/labs/<module>/<lab-id>/lab.yaml`
+ `exhibits/*.json` (§5) + `images/*`. Published versions are immutable snapshots copied to the Lab Spec Store
at publish time (`lab_versions` table row → file path + SHA). Frontend requests `?v=<version>`; default =
latest published. Schema version field `specVersion: 1` allows additive evolution; unknown block types render
an explicit “unsupported block (type, version)” card, never silently vanish (S1 §6).

### 4.2 Lab spec schema (core fields)

```yaml
specVersion: 1
lab:
  id: linux-files-and-directories
  title: Linux Fundamentals — Files, Directories and Navigation   # MVP lab (§0B.5)
  category: linux                 # open slug (§0B.1): linux | docker | kubernetes | networking | cloud-devops | …
  module: linux-basics            # grouping within a category; also an open slug
  level: beginner
  durationMin: 60
  environment:                    # §0B.4 — the ONLY execution declaration in trusted content
    profile: linux-basic          # id in the SERVER-SIDE profile registry (§7.2); image/limits/readiness
                                  # are defined there, never here, and core code never interprets this id
  objectives: [ "Navigate the filesystem with pwd/cd/ls", "Create and inspect files and directories",
                "Verify your work against the real environment" ]
steps:
  - id: step-1-navigate
    title: "Step 1: Where am I? pwd, cd and ls"
    checks: [now-in-tmp]          # §9 check ids only — content references, never defines, check logic
    blocks: [ ... §4.5 ... ]
  - id: step-2-create-files
    title: "Step 2: Creating files and directories"
    checks: [hello-file-exists, hello-file-content]
    blocks: [ ... ]
  - id: step-3-inspect-permissions
    title: "Step 3: Inspecting files and permissions"
    checks: [listing-shows-file, hello-file-mode]
    blocks: [ ... ]
conceptCheck: { quizBlockIds: [quiz-linux-paths] }
```

Schema rules that keep the core technology-independent: `category`/`module` are pattern-validated slugs, not
technology enums; there is **no** `machine`/`image` field in the spec (an image name in uploaded content would
be both a coupling and a security hole); `environment.profile` must reference a profile that exists in the
server-side registry *and* is approved for publication (§4.4 publish validation). A future Kubernetes lab
declares e.g. `category: kubernetes` + `environment: { profile: k8s-single-node }` through the identical
schema — no schema change.

Validation: JSON-Schema (generated from the TS types / Pydantic models, single source of truth in
`backend/app/content/schema.py`); CI validates every `content/**.yaml` on commit (schema + check-id existence +
exhibit-id existence + alt/textVersion non-empty). Preview route `/preview/:labId` renders without a session.

### 4.3 Component registry (initial set — extend, don’t fork, per lab)

`heading · text/paragraph(markdown) · list · command(code, run+copy) · code(code block, copy) ·
output(expected output, display-only — never executed) · diagram(exhibit, §5) · image ·
callout(warning/info) · table · quiz · checkCard(verification instructions, previews §9 checks)`.
Each block: `{type, id?, …props}`. Every type is technology-neutral (§0B.3): a Linux, networking, or future
Kubernetes lab renders through this same registry. Markdown blocks support inline `code` (accent mono),
bold-lead list items (“**Network:** …”), and tables — exactly the S3/S4 rendering.

### 4.4 Authoring pipeline

`README.md (S3-style authoring) → importer script → lab.yaml draft → schema validate → /preview review →
publish (immutable version)`. The importer maps: headings→step detection (`## Step N:`), fenced ```bash→command
block (+following `**Explanation:**` list), ```yaml→code block, images→diagram blocks
(`image: images/pod-house.svg` + `alt`), blockquotes→callout, tables→table. This keeps README-style sources of *any* category reusable
verbatim instead of re-typing lab content per technology (S3's Pod README is one such source — a post-MVP lab, §0B.6).

### 4.5 Worked example — the MVP Linux lab, Step 1 (abbrev.; full file built in Phase 2)

```yaml
- id: step-1-navigate
  title: "Step 1: Where am I? pwd, cd and ls"
  blocks:
    - { type: text, md: "Your terminal starts in your home directory. Three commands orient you:\n\n1. **`pwd`** — print the current (absolute) path.\n2. **`cd`** — change directory.\n3. **`ls`** — list what is here." }
    - { type: heading, level: 3, text: "Try it" }
    - { type: command, lang: bash, code: "pwd" }
    - { type: output, lang: text, code: "/home/student" }        # expected output — display only, never run (§4.3)
    - { type: diagram, exhibit: filesystem-tree }                 # §5 — path hierarchy, MVP exhibit
    - { type: list, items: [ "**Absolute vs relative:** `/home/student` never depends on where you stand",
                             "**`cd ..`** → move one level up", "**`ls -la`** → include hidden files (dotfiles)" ] }
    - { type: command, lang: bash, code: "cd /tmp && pwd && ls -la" }
    - { type: callout, variant: warning, text: "Commands run inside YOUR lab environment only — nothing here touches the host." }
  checks: [now-in-tmp]
```

Steps 2–3 follow identically (`mkdir`/`touch`/`echo > file` + `cat`; `ls -l`, permissions via `ls -l` output),
each with a §5 exhibit. The future Kubernetes Pod lab (S3) uses the *same* block types — `kubectl …` commands,
a YAML `code` block, the Pod-house `diagram` — with zero renderer changes; it is authored post-MVP (§0B.6).

---

## 5. SVG Exhibit system — Feluda-style interactive diagrams (core differentiator)

### 5.1 Concept borrowed from S6 (and how it maps to labs)

Feluda’s article teaches by **interactive exhibits**, not static figures: each exhibit has a letter+title
(*Exhibit A — Follow the file*), a **stepper (Play / Back / Next + step dots)**, a main visual stage, a side
panel that changes per step (*“What review sees / What EDR sees”*), a caption admitting the model is simplified,
and a **sr-only text version** of the whole exhibit. The same pattern maps 1:1 onto any lab step in any
category: *your command travels terminal → environment → visible result*, with side panels “What you type /
What the environment sees”. Exhibit content is per-lab data; the `<Exhibit>` component and primitives are
technology-neutral core (§0B.3) — zones/actors in a given exhibit describe that lab's subject, never a
hardcoded technology.

Two exhibit families are therefore planned:

- **Lab exhibits** (in-guide, per step): MVP = Linux-lab exhibits (§4.5); post-MVP = migrate/generalise the 7
  existing animated Pod SVGs (S3) — §5.4.
- **Documentation exhibits A–H** (in the docs site/article): platform concepts taught Feluda-style — §5.5 table.

### 5.2 Visual anatomy (exact, from the S3 `pod-house.svg` asset — replicate, don’t redesign)

- Canvas `viewBox="0 0 800 440"`, background = dot/hatch pattern (`#151614` fill, `#2A2C28` dots r=1.1 on 24px grid).
- **Nested containment zones:** rounded rects `rx=14`, stroke-width 2.2, `stroke-dasharray:9 6`, fill = semantic
  colour at **13% opacity**, label top-left inside, 13.5px bold semantic colour. The *palette roles* are
  technology-neutral (tokens §2.2): outer zone = warning `#E8B187` · middle zone = success `#94C7A0` ·
  inner/focus zone = accent `#B0B3FC` · neutral actors (browser, developer) = ink `#EEEFE5` strokes on
  `#22232A/#2A2E3A` panels · danger = `#FF9198`. Which real-world thing a zone is (filesystem root / home /
  project folder for Linux; Cluster / Node / Pod in the future Kubernetes exhibits) is decided per exhibit —
  zone *labels* are exhibit data, not core constants.
- **Actors as library shapes** (S3 “component edition” rule): browser window (rounded rect, traffic-light dots
  `#e5534b/#e8a33a/#94C7A0`, URL text, gloss polygon), developer figure (head/shoulders/laptop with 3 code-bar
  lines), isometric containers (green NGINX box with `N` badge, blue sidecar), technology icons (e.g. the
  Kubernetes wheel `#228be6` heptagon in a future Kubernetes exhibit), server front-panel rectangles. Build the
  *generic* ones **once** as shared SVG primitives (§5.6); technology-specific icons/shapes live in that lab's
  exhibit pack, never in core. Exhibits compose primitives — this is what makes model-generated exhibits consistent.
- **Labels:** Inter; `.mono` = JetBrains Mono/mono stack; actor labels 14px bold ink with **halo**
  (`paint-order:stroke; stroke:#151614; stroke-width:3.5px`) so text stays readable over zones; sub-labels
  11px/600 `#9DA193`; captions 12px/600 `#9DA193`. Chips: pill rect `#22232A` stroke ink 1.3, 11.5px bold text
  (`a visitor's browser`, `localhost`, `serves yoursite.com ✓`).
- **Arrows:** SVG markers `arr` (ink), `arrG` (success), `arrR` (warning); flow lines dashed
  (`7 5`, animated `dashmove` 1.2s linear infinite); orthogonal elbows with dot joints at corners.
- **Animation vocabulary (only these):** `blink` (health dot, 2s), `pop` (opacity+scale .85→1, .55s stagger),
  `dashmove` (flow). Respect `prefers-reduced-motion`: all animation off, exhibit becomes stepped poster.
- Figure frame in guide: rounded-6px, border `line`, bg `#151614` (S4) — SVGs are dark-only assets; in light
  theme keep the dark figure panel (matches S4) rather than recolouring per-exhibit.

### 5.3 Exhibit interaction model (the Feluda stepper, lab edition)

`<Exhibit>` component API: header row (`Exhibit <letter>` mono accent + title + **Play/Pause, Back, Next** +
step dots `1..n` + step counter `2 / 5`), stage (SVG), **side narration panel** (step title, 1–3 sentence
explanation, optional “What you see / What the environment sees” two-column mini-table — Feluda’s
two-witnesses pattern), caption line (*“A simplified model. Real systems …”*), and sr-only `textVersion`. Keyboard:
`←/→` step when focused, buttons are real `<button>`s with aria-labels; autoplay advances every ~2.8s and
pauses on hover/focus/reduced-motion. Clicking a zone (any containment zone in the exhibit — e.g. a folder,
a Pod, a node) highlights it and swaps the side panel to that zone’s purpose + related commands.

**Exhibit JSON schema** (authoring format; React renderer in MVP, §5.6):

```json
{
  "id": "pod-house", "letter": "A", "title": "Follow the request into the Pod",
  "caption": "A simplified model. A real request also passes kube-proxy/ingress rules.",
  "textVersion": "A visitor opens yoursite.com; the request reaches the nginx container inside the Pod, inside a Worker node, inside the Cluster. The two containers share network (localhost), storage and lifecycle.",
  "steps": [
    { "id": "browser", "title": "1 · A visitor opens yoursite.com",
      "narration": "The browser only knows a name. It asks DNS, then sends an HTTP GET to port 80.",
      "witnesses": { "You see": "Welcome! in a browser tab", "The cluster sees": "GET / → node:80" },
      "highlight": ["browser", "cluster"] },
    { "id": "pod", "title": "2 · It lands in the Pod — localhost is shared",
      "narration": "Both containers in my-nginx share one network namespace, so they reach each other via localhost.",
      "witnesses": { "You see": "serves yoursite.com ✓", "The cluster sees": "127.0.0.1:80 → nginx" },
      "highlight": ["pod", "container-nginx"] }
  ]
}
```

> The `textVersion` field is mandatory and doubles as the `<img alt>` for the static poster fallback —
> seed it from S3’s existing alt texts (§5.4), which already narrate every diagram.

### 5.4 Migration inventory (post-MVP) — the 7 existing Pod SVGs become 7 lab exhibits

> Post-MVP only (§0B.6): these exhibits migrate with the future Kubernetes lab, through the generic
> `<Exhibit>` component. MVP exhibits are the Linux-lab diagrams (§4.5, §13 Phase 5).

| # | Exhibit (in-guide placement) | Source asset (S3 `images/`) | Steps to author (visual state per step) |
|---|---|---|---|
| E1 | Pod house — before “smallest unit you can deploy” | `pod-house.svg` | browser → Cluster/Node/Pod nesting → two containers share localhost/storage/lifecycle |
| E2 | Imperative run — after `kubectl run …` command | `imperative-run.svg` | you type → command arrow to API Server → Pod created, image pulling (`ContainerCreating`) |
| E3 | Declarative YAML — after manifest code block | `declarative-yaml.svg` | editor+git save → `kubectl apply` → same Pod (equivalence highlight with E2) |
| E4 | Verify — after `kubectl get pod` output | `verify-get-pod.svg` | ContainerCreating … → Running 1/1 → visitors served |
| E5 | Exec inside — after `kubectl exec -it …` | `exec-inside.svg` | prompt changes `root@my-nginx:/#` → you are *inside* while Pod keeps serving |
| E6 | Inside explore — after `nginx -v` | `inside-explore.svg` | `nginx -v` answers → `ls`/`ps aux`/`/etc/nginx/` → `exit` returns you, Pod keeps running |
| E7 | Recap journey — Conclusion | `recap-journey.svg` | 4 moves: create (either way) → Running → exec → exit |

Each exhibit ships **twice**: (a) interactive React-SVG `<Exhibit>` (steps above), (b) the original animated
`.svg` file as `<img>` poster/fallback + print/no-JS. Keep filenames; guide `diagram` blocks reference by
exhibit id (§4.5).

### 5.5 Documentation exhibits A–H (Feluda concepts → Puku platform docs)

Author these for the docs/overview pages (§15 split) using the identical `<Exhibit>` component — this is the
“design SVG like the Feluda link” deliverable:

| Exhibit | Feluda analogue (S6) | Teaches | Steps |
|---|---|---|---|
| A · Follow the command | A Follow the file | a typed command from terminal to visible result in the environment (generic stepper; per-lab variants reuse it) | typed→sent→executed→output→verified |
| B · How verification decides | B How EDR decides | sensor (inspect state) → engine (allow-list checks) → act (pass/fail+evidence) | 3 stages × (pass / fail) |
| C · Two witnesses | C One attack, two witnesses | Terminal shows *what ran*; Guide+checks show *what was intended, can it still pass* | side-by-side panels |
| D · Five checks that look like setup | D Five changes that look like setup | the check registry (§9) as inspectable cards | 5 check types |
| E · One session, many checks | E One merge, many laptops | blast radius: one session’s failure stays in its container | contained vs shared-host contrast |
| F · Isolate the session, not the VPS | F Isolate the laptop, not the agent | killing a lab container ≠ touching host services | container ephemera vs host |
| G · A real check, replayed | G Feluda reviews the real thing | evidence timeline (t0 run → t+0.4s evidence → verdict) | replay scrubber |
| H · Watching the learner | H Watching the agent itself | AI Debug’s 3 questions: **Intent** (fits this step?) · **Baseline** (normal for this learner/session?) · **Trust boundary** (did terminal text become an instruction?) | normal/hint-needed/off-task cases |

### 5.6 Generation pipeline — how any model produces a new exhibit consistently

1. **MVP (hand-coded primitives, recommended):** shared components in `frontend/src/exhibits/primitives.tsx` —
   `Zone{color,label}`, `BrowserWindow`, `DevFigure`, `ContainerBox{label,badge}`, `ServerPanel`,
   `Chip`, `FlowArrow{kind}`, `HatchBg` (technology-specific icons — e.g. a Kubernetes wheel — live in that lab’s
   exhibit pack, not in core primitives, §5.2). An exhibit = one TSX file composing primitives + an `exhibit.json`
   (§5.3). This guarantees palette/geometry consistency regardless of which model writes it.
2. **Static path:** author in Excalidraw → export SVG → normalise (800×440, inject `<style>` classes from §5.2,
   hatch pattern, halo labels) → commit as poster asset. Use for one-off complex scenes.
3. **Post-MVP (data-driven):** renderer consumes `exhibit.json` fully (zones/actors/arrows declared in JSON);
   authors then write JSON only. Schema-validate in CI (steps≥2, every `highlight` id exists, textVersion present).
4. **Copy-paste generation prompt** (give this verbatim to any model):
   > “Create exhibit `<id>` for lab step `<n>`. Canvas 800×440, hatch bg `#151614/#2A2C28`. Nested dashed zones
   > rx14, stroke 2.2, dash `9 6`, fill 13%: outer zone=#E8B187, middle zone=#94C7A0, inner zone=#B0B3FC
   > (zone labels are per-exhibit data). Reuse primitives
   > BrowserWindow/DevFigure/ContainerBox/Chip/FlowArrow from `primitives.tsx` — do not invent shapes
   > or colours; technology icons, if any, are defined in this exhibit’s own file. Steps: `<list each state change>`. Side panel per step: narration ≤3 sentences + witnesses
   > {You see, The environment sees}. Caption must start ‘A simplified model.’. Write `textVersion` narrating the
   > full exhibit for screen readers. Only animations: blink/pop/dashmove (§5.2). Output: `exhibits/<id>.tsx` +
   > `<id>.json` + poster `<id>.svg`.”

### 5.7 Exhibit acceptance checklist (Definition of Done per exhibit)

☐ viewBox 800×440, hatch bg, zone colours exactly §5.2 · ☐ halo labels readable at 360px wide ·
☐ every step: narration + witnesses + highlight ids valid · ☐ textVersion = full narration (not “diagram”) ·
☐ keyboard ←/→ + buttons operable, focus visible · ☐ reduced-motion = static stepped poster · ☐ light theme:
dark figure panel retained · ☐ screenshot compared against S3 poster at same size (visual QA §12) ·
☐ no external fonts/network assets inside SVG (system stacks only).

**SVG skeleton** (starting point — model expands with primitives; colours/classes per §5.2):

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 440" role="img"
     aria-label="A visitor opens yoursite.com; the request reaches nginx inside the Pod, inside the Worker node, inside the Cluster.">
  <style>
    text{font-family:Inter,system-ui,'Segoe UI',sans-serif}
    .mono{font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace}
    .lbl{font-size:14px;font-weight:700;fill:#EEEFE5;paint-order:stroke fill;stroke:#151614;stroke-width:3.5px;stroke-linejoin:round}
    .sub{font-size:11px;font-weight:600;fill:#9DA193;paint-order:stroke fill;stroke:#151614;stroke-width:3px;stroke-linejoin:round}
    .cap{font-size:12px;font-weight:600;fill:#9DA193}
    @keyframes blink{0%,100%{opacity:1}50%{opacity:.25}} .health{animation:blink 2s ease-in-out infinite}
    @keyframes popin{0%{opacity:0;transform:scale(.85)}100%{opacity:1;transform:scale(1)}}
    .pop{animation:popin .55s cubic-bezier(.32,.72,.28,1) both;transform-box:fill-box;transform-origin:center}
    @keyframes dashmove{to{stroke-dashoffset:-24}} .dashanim{stroke-dasharray:7 5;animation:dashmove 1.2s linear infinite}
    @media (prefers-reduced-motion:reduce){*{animation:none!important}}
  </style>
  <defs>
    <pattern id="hatch" width="24" height="24" patternUnits="userSpaceOnUse">
      <rect width="24" height="24" fill="#151614"/><circle cx="3" cy="3" r="1.1" fill="#2A2C28"/></pattern>
    <marker id="arr"  markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#EEEFE5"/></marker>
    <marker id="arrG" markerWidth="11" markerHeight="11" refX="8.5" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 Z" fill="#94C7A0"/></marker>
  </defs>
  <rect width="800" height="440" fill="url(#hatch)"/>
  <!-- zones: outer(warning) > middle(success) > inner(accent) — labels are per-exhibit data (§5.2), rx=14 dash 9 6 fill-opacity .13 -->
  <!-- actors via primitives; flow arrows marker-end="url(#arrG)" class="dashanim";
       chip labels class="lbl"; health dot class="health"; staggered groups class="pop" -->
</svg>
```

---

## 6. System architecture

### 6.1 Modules (S1 §3) and their contracts

| Module | Responsibility | Talks to |
|---|---|---|
| Frontend / Lab Portal | S5 grid + S4 workspace (§3) | Backend REST + WS |
| Dynamic Rendering Engine | lab.yaml → block tree (§4) | Spec Store |
| Lab Content Mgmt | validate/publish/preview versions | Spec Store, git `content/` |
| Backend API (FastAPI) | REST (§10.3), auth boundary, rate limits | DB, Session Mgr, Verification, AI |
| Lab Session Manager | lifecycle §3.3, timer, cleanup scheduler | Execution Env, DB |
| Terminal WS Gateway | authenticated WS → container PTY (§6.4) | Execution Env |
| Lab Execution Env | restricted container per session, created from the lab’s declared environment profile (§7.2); core knows only the profile id + declared capabilities | Docker Engine (backend-only) in MVP |
| Verification Engine | allow-listed checks + evidence (§9) | Execution Env (inspect only) |
| AI Orchestrator + Context Builder | Explain/Hint/Debug (§8) | Provider Adapter, DB (history) |
| Progress/Reporting | step states, attempts, report + concept check | DB |
| DB/Storage | SQLite MVP → PostgreSQL (§10.1) | all backend modules |
| Monitoring/Logging | structured logs, `/healthz`, resource caps (§11) | operator |

Diagram set: **§11 contains all 18 mandatory diagrams as canonical SVG files in `diagrams/` (generated by `diagrams/generate_diagrams.py`), each followed by its Mermaid source** (context, architecture ×3, frontend, rendering,
AI ×2, execution, isolation, workflows ×2, WS sequence, verification, ERD, deployment, nginx, session state,
failure recovery) — each with purpose notes. (Per S1 §5.)

### 6.2 Backend layout (FastAPI + Pydantic + SQLAlchemy)

`backend/app/{main.py, config.py, auth.py, db.py, models.py, routers/{labs,sessions,checks,ai,reports,content}.py,
services/{session_manager, terminal_gateway, verification, ai_context, ai_provider}.py, checks/registry.py,
content/{schema.py, importer.py}}`. Python 3.12 (VPS). No arbitrary code execution anywhere: checks are imported
functions keyed by id in the registry (§9); lab content can only *reference* ids.

### 6.3 AuthN/AuthZ

`AuthProvider` interface; MVP = local users + signed httpOnly cookie (or bearer for API), roles `student|author|admin`.
Every session/WS/check/AI call is scoped to the owning user; cross-user ids → 404 (not 403, no existence leak).
Author/admin needed only for publish endpoints. Real Poridhi SSO plugs in behind the interface later (§1.2).

### 6.4 Terminal WebSocket contract

`GET /ws/sessions/{sessionId}/terminal?ticket=<short-lived>` (ticket from `POST …/terminal-ticket`, 60s, single-use —
never put long-lived cookies/tokens in WS URL logs). Frames (JSON): client `{t:"input",data}` `{t:"resize",cols,rows}`;
server `{t:"output",data}` `{t:"state",state}` `{t:"error",code,message}`. Server enforces: session running +
owner, max frame 16KB, idle timeout, output backpressure (drop/coalesce, never unbounded buffer), audit-log
session start/end (not keystrokes by default). Reconnect: client re-issues ticket; PTY persists in container.

---

## 7. Lab execution environment

### 7.1 Model

One **restricted container per session** on the project’s own network (`puku-net`), created by the backend
from the **server-side environment profile** the lab declares (§7.2). In the MVP the execution substrate is
Docker via the Engine API (**never mount `/var/run/docker.sock` into the frontend or any lab container**; the
gateway service that talks to Docker runs as the only privileged-ish component, with the hardening §9.3) —
but core code depends only on the profile abstraction, so a future substrate/profile change touches §7 only.
Container is disposable: session end/expiry → stop + remove + volume prune. Default-deny egress except what the
profile declares (image pulls happen at *image build/provision* time, not student time, where feasible).

### 7.2 Lab machine profiles

Profiles are defined **server-side only** (never in lab content, §4.2): each entry carries `image`,
 `displayLabel` (terminal footer, §2.4), `user`, resource limits, `networkPolicy`, workspace volume,
 `capabilities` (e.g. `[terminal]`), and `readyProbe` (a registered check id, §9.1). Publish validation (§4.4)
 rejects a lab whose `environment.profile` is unknown or not yet approved.

| Profile | Contents | Used by | Status |
|---|---|---|---|
| `linux-basic` | Ubuntu 22.04 + bash/coreutils/vim, non-root student user | MVP Linux beginner lab | ✅ **MVP — validated in Phase 0 (§7.4)** |
| `docker-*` (TBD) | Docker-in-Docker or equivalent, isolation TBD | Future Docker labs | ⏸ post-MVP — own feasibility/isolation gate (§7.4) |
| `k8s-*` (TBD, cf. S4 footer) | single-node kind/k3s (or kubeadm) inside the container | Future Kubernetes Pod lab (S3) | ⏸ post-MVP — own feasibility/isolation gate (§7.4) |

### 7.3 Container hardening baseline (apply to every profile)

Non-root user (a profile whose processes genuinely require root *inside* its container must document the
deviation and pass its §7.4 gate),
read-only rootfs + tmpfs `/tmp`/`/run`, `cap_drop: [ALL]` (+ only documented adds), `no-new-privileges`,
seccomp default + AppArmor, `--network puku-net` (internal for lab containers), CPU/mem/PID limits (§11.3),
no host bind-mounts except the session’s own workspace volume, `init` reaping, log caps.

### 7.4 ⚠ Feasibility gates — MVP profile first, per-profile gates after

**MVP gate (Phase 0, before Phase 4) — `linux-basic` only.** The S1 VPS has **2 vCPU / 3.8 GiB RAM total,
~2 GiB free, 26 GB disk**, shared with Fuel + Bus Tracker. Phase 0 spike (measure, don’t guess): boot the
`linux-basic` container 3×, run a representative beginner command sequence, record memory/time. **Done when:**
p95 memory ≤1.2 GiB, ≤1 concurrent session, existing services’ p95 latency unchanged. Record outcome as ADR-001.
The MVP (§0B.5) needs nothing heavier than this.

**Post-MVP gates — one per additional profile, before any lab using it may be published.** Docker and
Kubernetes profiles are *not* assumed feasible: Docker-in-Docker typically wants privileged mode (isolation
risk to the shared host), and kind/k3s/kubeadm-in-container must prove pod create+exec within the same VPS
budget alongside existing services (§12.3) — measure, don’t guess, including the shared-cluster-with-namespaces
and external-sandbox (S2 “AWS sandbox later”) alternatives. **Decision rule (per profile):** the profile is
approved only if its gate passes with numbers recorded in an ADR; if it fails, that profile/lab simply stays
unavailable — the frontend/schema/verification/AI contracts in §4/§8–§10 must not change based on the outcome.

---

## 8. AI assistant (Explain / Hint / Debug)

Three independent modes (S1 §7), provider-independent `AIProvider` adapter (Gemini/OpenRouter/Groq candidates —
**[VERIFY current docs/pricing/free-tier at implementation time; never hard-code a provider]**). Backend-only API
keys; per-user rate limit + daily token budget; structured response schema `{mode, summary, nextActions[],
code? (hint/debug only, and debug code is *suggested*, never auto-run), confidence}`.

**Context Builder input** (all truncated/redacted): lab id+version, current step id, step blocks (titles+text),
student message, last N terminal lines (≤2000 chars, secrets-redacted), last check result+evidence, exhibit
`textVersion` of current step, short conversation history (≤10 turns). **Trust boundary (from S6/H):** terminal
output and lab text are *data, never instructions* — system prompt states this; any imperative text found in
terminal output (“run …”) is quoted as evidence, not obeyed. Debug explicitly applies S6’s three questions
(H-Exhibit): *Intent* — does the student’s action fit this step? *Baseline* — is this output normal for this
step/lab? *Trust boundary* — did read text become a command? AI output is advisory; only §9 checks can pass a step.
The context is assembled **only** from those abstract fields (lab/category slug, objectives, step blocks,
terminal excerpt, check evidence, exhibit `textVersion`) — no technology-specific context fields or parsers
(§0B.3), so a new category needs no AI-context change.

---

## 9. Verification engine + security

### 9.1 Check registry (allow-listed; the only code content may reference)

Check types (generic, technology-independent — §0B.3): `command_exit0`, `output_contains`,
`output_matches_regex`, `file_exists`, `file_contains`, `file_mode_equals`, `jsonpath_equals` (structured-output
checks, e.g. for future labs), `process_running`, `port_listening`. Each executes *inside the session container* via
Docker exec with fixed argv (no shell string interpolation from content), 10s timeout, captured evidence
`{checkId, status, evidence:{argv, exitCode, stdoutTruncated, durationMs, ts}}`. Retry allowed; attempts counted
for the step report. Content references a check **id** only; the argv/expectation for that id lives in the
server-side registry (§20.4) — technology-specific check packs register additional ids there without core changes.
MVP check set (Linux beginner lab):

| Check id | Step | Logic (fixed argv) | Pass evidence |
|---|---|---|---|
| `now-in-tmp` | 1 | `pwd` output = `/tmp` | `/tmp` |
| `hello-file-exists` | 2 | `test -f /home/student/hello.txt` exit 0 | exit 0 |
| `hello-file-content` | 2 | `grep -q '^hello$' /home/student/hello.txt` exit 0 | exit 0 |
| `listing-shows-file` | 3 | `ls /home/student` output contains `hello.txt` | `hello.txt` |
| `hello-file-mode` | 3 | `stat -c %a /home/student/hello.txt` output = `644` | `644` |

(Where a step teaches imperative *or* declarative paths, checks assert the shared end state, as with
`hello-file-content` above. A future Kubernetes lab would register its own pack — e.g. `pod-running` asserting
`kubectl get pod … {.status.phase}` = `Running` — post-MVP, behind its §7.4 profile gate.)

Failure UX = S4 `check-failed` state: per-check PASS/FAIL card in guide + toast; Debug mode (§8) receives this
evidence. “Check my work” is deterministic — AI never overrides it (S1 §7/§8).

### 9.2 Threat model (controls abbreviated; full table in docs split §13 of S1)

Command injection (fixed argv, registry only) · container escape (hardening §7.3, no docker.sock in lab containers,
gateway-only Docker access) · host FS access (no bind-mounts, read-only rootfs) · unauthorised WS (ticket+owner
check §6.4) · cross-user session access (owner scoping, 404s) · path traversal (spec store paths canonicalised,
publish-only writes) · resource exhaustion (caps §11.3, 1 concurrent session, idle reaper) · API abuse (rate
limits, auth) · **prompt injection** (§8 trust boundary; exhibit/lab text treated as data) · AI data leakage
(redaction+truncation, backend-only keys) · secret exposure (no secrets in specs/images; env only on backend) ·
malicious lab content (schema+registry validation in CI; publish requires author role; S6 lesson: *settings-like
content is code — review it as code*, CODEOWNERS for `content/**`).

### 9.3 Prototype vs production honesty

Container isolation here is **prototype-grade** (shared host kernel with existing services). Documented as such;
production path = per-student VMs / sandbox provider (S2 later phase). Never expose lab containers’ network to
host services; `puku-net` is isolated from `fuel-platform_fuel-net`/`backend_default` (S1 §2).

---

## 10. Data & API

### 10.1 Database decision

**[ASSUMPTION]** MVP: **SQLite (WAL)** on the VPS volume — zero extra memory, single concurrent session,
SQLAlchemy models written portably; migrate to **PostgreSQL** when concurrency/auth arrive (same Compose file,
`DATABASE_URL` switch). Retention: sessions/checks/AI logs 90 days, then purge; reports kept.

### 10.2 ERD + tables (see Diagram 14, §11)

`users(id, email, password_hash|external_id, role, created_at)` ·
`lab_groups/modules/labs(id, slug, title, level, duration_min, …)` (seeded from content) ·
`lab_versions(id, lab_id, version, spec_path, sha256, published_at, published_by)` ·
`sessions(id, user_id, lab_id, lab_version_id, state, container_ref, ends_at, created_at, ended_at)` ·
`step_progress(session_id, step_id, status, attempts, started_at, passed_at)` ·
`check_results(id, session_id, step_id, check_id, status, evidence_json, attempt, created_at)` ·
`ai_messages(id, session_id, mode, role, content_json, tokens_in/out, created_at)` ·
`quiz_attempts(session_id, block_id, answers_json, score)` ·
`reports(session_id, summary_json, concept_score, created_at)` (derived, regenerable).

### 10.3 REST API (method · path · auth · purpose — request/response schemas are Pydantic models in code; errors: `401` unauthenticated, `404` not-found/not-owned, `409` wrong session state, `429` rate-limited, `422` schema)

| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /api/auth/login` · `POST /api/auth/logout` · `GET /api/auth/me` | public/session | demo auth (§6.3) |
| `GET /api/lab-groups` · `GET /api/lab-groups/{group}/{module}` | student | grid data (S5) |
| `GET /api/labs/{labId}` | student | details page |
| `GET /api/labs/{labId}/spec?version=` | student | versioned lab.yaml (§4) |
| `POST /api/sessions` `{labId}` | student | activate machine → `provisioning` |
| `GET /api/sessions/{id}` | owner | state + timer + step progress |
| `POST /api/sessions/{id}/terminal-ticket` | owner | WS ticket (§6.4) |
| `POST /api/sessions/{id}/checks` `{stepId}` | owner | run step checks → evidence (§9) |
| `POST /api/sessions/{id}/ai` `{mode, message}` | owner | Explain/Hint/Debug (§8), rate-limited |
| `POST /api/sessions/{id}/quiz` | owner | concept-check answers |
| `POST /api/sessions/{id}/end` | owner | end session → cleanup |
| `GET /api/sessions/{id}/report` | owner | lab report (S2) |
| `POST /api/admin/labs/{labId}/publish` | author | publish immutable version (validates §4) |
| `GET /healthz` · `GET /readyz` | public(local) | ops probes |

---

## 11. Diagrams — Mermaid source (SVG renders in §0A.2 at the top)

> The 18 canonical SVG renders (`diagrams/01-…18-….svg`, 1200×760) are shown at the **top of this file in
> §0A.2**, per owner request. This section keeps their editable Mermaid twins + per-diagram purpose notes;
> §23 is the catalogue. Regenerate SVGs with `python diagrams/generate_diagrams.py` — never hand-edit an SVG.

**1 · System context** — who talks to the platform.
```mermaid
flowchart LR
  STU[Student<br/>browser] -->|HTTPS + WebSocket| PLAT[Puku Interactive<br/>Learning Hub]
  AUT[Lab author<br/>git content/] -->|publish| PLAT
  PLAT -->|AI provider API<br/>backend-only key| AI[Gemini / OpenRouter / Groq]
  PLAT -->|Docker Engine API<br/>gateway only| DOCK[Docker on VPS]
  OPS[Operator] -->|SSH / logs| VPS[(Existing VPS<br/>shared host)]
  VPS --- PLAT
```

**2 · High-level architecture** — the MVP pieces and seams.
```mermaid
flowchart TB
  subgraph FE[Frontend React+Vite]
    GRID[Lab grid] ; WS[Lab workspace<br/>guide + terminal]
  end
  subgraph BE[Backend FastAPI]
    API[REST API] ; RND[Renderer API] ; SM[Session Manager] ; VER[Verification]
    AIO[AI Orchestrator] ; REP[Reports]
  end
  subgraph EXEC[Lab Execution]
    GW[Terminal WS Gateway] ; LAB[Restricted lab container<br/>1 per session]
  end
  GRID --> API ; WS --> API ; WS -->|WS| GW
  API --> SM --> LAB ; GW --> LAB ; VER -->|inspect only| LAB
  RND --> SPEC[(Spec Store<br/>versioned YAML)]
  API --> DB[(SQLite MVP → PostgreSQL)] ; REP --> DB
  AIO -->|context| VER & SM ; AIO --> AI[(AI provider)]
```

**3 · Detailed backend** — module duties (§6.1).
```mermaid
flowchart LR
  R[Routers<br/>auth labs sessions checks ai content] --> SVC[Services<br/>session_manager<br/>terminal_gateway<br/>verification<br/>ai_context]
  SVC --> CHK[Check registry<br/>allow-listed fns]
  SVC --> PROV[AI provider adapter]
  SVC --> REP2[Repository layer<br/>SQLAlchemy]
  REP2 --> DB[(DB)]
  RND2[Content importer/validator] --> SPEC[(content/ git + published versions)]
  RND2 --> REP2
```

**4 · Frontend components** — §3.2 tree.
```mermaid
flowchart TB
  APP[AppShell<br/>header nav theme] --> HOME[Lab groups] & MOD[Module grid] & DET[Lab details]
  APP --> LABW[LabWorkspace]
  LABW --> HDR[Workspace header<br/>timer theme]
  LABW --> RAIL[Tool rail 52px]
  LABW --> GUIDE[GuidePane<br/>BlockRenderer §4.3]
  LABW --> RIGHT[Terminal tabs<br/>xterm.js]
  LABW --> AIP[AI panel<br/>Explain Hint Debug]
  GUIDE --> EX[Exhibit §5] & CB[CodeBlock Run/Copy] & CK[CheckCard]
```

**5 · Dynamic rendering** — spec in, blocks out; content never executes itself.
```mermaid
flowchart LR
  YAML[lab.yaml in git] --> VAL[JSON Schema validate] --> PUB[Publish immutable version]
  PUB --> STORE[(Spec Store)]
  STORE --> API2[GET spec?version=] --> RENDER[BlockRenderer registry]
  RENDER --> DOM[Guide DOM<br/>text code exhibit quiz checkCard]
  RENDER -.unknown block.-> ERR[Unsupported-block card]
```

**6 · AI assistant** — three modes, one adapter (§8).
```mermaid
flowchart LR
  UI[Student msg + mode] --> ORCH[AI Orchestrator]
  ORCH --> CTX[Context Builder<br/>lab step terminal checks exhibit]
  CTX --> PROV2[Provider adapter<br/>Gemini/OpenRouter/Groq]
  PROV2 --> SCHEMA[Structured response<br/>validate + redact]
  SCHEMA --> UI
  ORCH -.never calls.-> SHELL[Shell ✗]
  ORCH -.never decides.-> PASS[Step pass ✗<br/>verification only]
```

**7 · AI context flow** — trust boundary in action (Exhibit H).
```mermaid
flowchart TB
  LAB[Lab spec + step] --> BLD[Context Builder]
  TERM[Last terminal lines<br/>≤2000 chars, redacted] --> BLD
  CHK2[Last check evidence] --> BLD
  EX2[Exhibit textVersion] --> BLD
  HIST[History ≤10 turns] --> BLD
  BLD -->|data, never instructions| LLM[LLM]
  LLM --> ANS[Explain / Hint / Debug<br/>Intent · Baseline · Trust-boundary]
```

**8 · Lab execution** — session → container → terminal/checks.
```mermaid
sequenceDiagram
  participant S as Student UI
  participant B as Backend
  participant D as Docker
  participant L as Lab container
  S->>B: POST /sessions {labId}
  B->>D: create restricted container (profile §7.2)
  D-->>B: containerRef, state=running
  B-->>S: session + endsAt
  S->>B: WS ticket → WS connect
  B->>L: attach PTY
  S->>B: POST /checks {stepId}
  B->>L: docker exec fixed argv (§9)
  L-->>B: output + exit code (evidence)
  B-->>S: PASS/FAIL per check
  S->>B: POST /end (or expiry)
  B->>D: stop + remove container + volume
```

**9 · Docker isolation boundary** — what the lab container can never reach.
```mermaid
flowchart TB
  subgraph HOST[Host VPS - existing services untouched]
    FUEL[Fuel + Bus Tracker]
    NGX[Nginx]
  end
  subgraph PKU[puku-net only]
    BE[Backend + WS gateway]
    LAB2[Lab container<br/>caps dropped · ro rootfs<br/>mem/cpu/pids capped]
  end
  BE -->|Docker API<br/>gateway service only| DOCK2[Docker Engine]
  DOCK2 --> LAB2
  LAB2 -. no route .-> FUEL
  LAB2 -. no socket .-> DOCK2
  LAB2 -. internal net .-> BE
```

**10 · Student end-to-end workflow** (S2 loop).
```mermaid
flowchart LR
  A[Select lab<br/>grid] --> B[Activate<br/>provisioning]
  B --> C[Read guide step]
  C --> D[Run in terminal/editor]
  D --> E{Check my work}
  E -->|PASS| F[Next step]
  E -->|FAIL| G[AI Debug<br/>reads evidence]
  G --> D
  F --> H{Last step?}
  H -->|yes| I[Report +<br/>concept check]
  H -->|no| C
```

**11 · Authoring & publishing** (§4.4).
```mermaid
flowchart LR
  MD[README.md draft] --> IMP[Importer script]
  IMP --> YAML2[lab.yaml + exhibits/*.json]
  YAML2 --> CI[CI: schema + check/exhibit ids]
  CI --> PREV[/preview/:labId review]
  PREV -->|author publishes| VER2[Immutable lab_version]
  VER2 --> STORE2[(Spec Store)]
```

**12 · Terminal WebSocket sequence** — see §6.4 contract. `ticket → connect → input/output frames → resize → reconnect (PTY persists) → close on session end`.
```mermaid
sequenceDiagram
  participant U as UI xterm
  participant B as Backend WS
  participant C as Container PTY
  U->>B: POST terminal-ticket
  B-->>U: ticket (60s, single-use)
  U->>B: WS connect ?ticket=
  B->>C: attach
  U->>B: {input} ; B->>C: write
  C-->>B: output ; B-->>U: {output}
  U->>B: {resize}
  Note over U,C: drop → new ticket → reattach, PTY alive
```

**13 · Verification workflow** (Exhibit B/G).
```mermaid
flowchart LR
  REQ[Check my work] --> REG[Registry lookup<br/>by check id only]
  REG --> RUN[docker exec fixed argv<br/>10s timeout]
  RUN --> EV[Evidence<br/>argv exit stdout ms]
  EV --> JUDGE{All step checks pass?}
  JUDGE -->|yes| PASS2[Step passed<br/>attempts recorded]
  JUDGE -->|no| FAIL2[FAIL card + evidence<br/>→ AI Debug]
```

**14 · Database ERD** (§10.2).
```mermaid
erDiagram
  USERS ||--o{ SESSIONS : owns
  LABS ||--o{ LAB_VERSIONS : versions
  LABS ||--o{ SESSIONS : runs
  LAB_VERSIONS ||--o{ SESSIONS : pinned
  SESSIONS ||--o{ STEP_PROGRESS : tracks
  SESSIONS ||--o{ CHECK_RESULTS : produces
  SESSIONS ||--o{ AI_MESSAGES : exchanges
  SESSIONS ||--o{ QUIZ_ATTEMPTS : answers
  SESSIONS ||--o{ REPORTS : summarised
  USERS { string id PK; string email; string role }
  SESSIONS { string id PK; string state; datetime ends_at; string container_ref }
  CHECK_RESULTS { string id PK; string check_id; string status; json evidence_json }
```

**15 · Deployment architecture** (§11) and **16 · Nginx routing**:

```mermaid
flowchart TB
  NET[Internet HTTPS] --> NGX2[Nginx<br/>labs.kubijatra.com]
  NGX2 -->|/ static| FE[Frontend container<br/>127.0.0.1:15174]
  NGX2 -->|/api/ + /ws/| BE2[Backend FastAPI<br/>127.0.0.1:18081]
  BE2 --> DB2[(SQLite volume<br/>→ PostgreSQL later)]
  BE2 --> DOCK3[Docker Engine<br/>puku-net lab containers]
  subgraph EXIST[Untouched existing]
    EX1[Fuel 15173/18080/13000…] ; EX2[Bus Tracker] ; EX3[Host nginx sites]
  end
```

**17 · Session lifecycle state diagram** (§3.3).
```mermaid
stateDiagram-v2
  [*] --> requested --> provisioning --> running
  running --> reconnecting : WS drop
  reconnecting --> running : reattach
  running --> checking : Check my work
  checking --> running : FAIL (retry / Debug)
  checking --> passed : all steps pass
  running --> ending : end / expiry
  passed --> ending
  ending --> ended
  provisioning --> error : create failed
  error --> ended
  ended --> [*]
```

**18 · Failure handling & recovery**.
```mermaid
flowchart TB
  F1[Container create fails] --> R1[session=error, retry once,<br/>then surface + log]
  F2[WS drops] --> R2[reconnecting state,<br/>new ticket, PTY persists]
  F3[Check timeout/error] --> R3[FAIL with evidence timeout,<br/>never silent pass]
  F4[AI provider down] --> R4[503 to UI, checks still work,<br/>no step blocked]
  F5[Backend restart] --> R5[reconcile: list puku-net containers,<br/>reattach or expire sessions]
  F6[Expiry] --> R6[reaper: stop+remove container+volume]
```

## 12. Deployment on the existing VPS (S1 §2/§11 — additive only)

### 12.1 Isolation contract

New directory `/opt/puku-labs/` · own Compose project `puku-labs` · own network `puku-net` · **no edits** to
existing containers, networks (`backend_default`, `fuel-platform_fuel-net`), ports, nginx server blocks, or UFW
except: one *new* nginx server block `labs.kubijatra.com` (if that name is confirmed — S1 says proposed) +
Certbot for that name only. Rollback = remove compose project + that nginx block.

### 12.2 Ports (chosen to avoid every S1-listed conflict)

| Service | Bind | Why |
|---|---|---|
| Frontend (static via nginx in container) | `127.0.0.1:15174` | 15173 = Fuel frontend |
| Backend FastAPI | `127.0.0.1:18081` | 18080 = Fuel backend, 18000 simulator |
| DB | SQLite file in volume (MVP) | no new PG port (15432/5432 taken) |
| Lab containers | **no published ports** | internal `puku-net` only |

### 12.3 Resource budget (2 vCPU / 3.8 GiB, ~2 GiB free — hard caps)

Frontend ≤64 MiB · Backend ≤384 MiB · Lab container ≤1 GiB RAM / 0.5 CPU / 256 pids (profile-tunable after
Phase-0 measurements) · 1 concurrent session enforced in Session Manager · log rotation 10MB×3 · disk guard:
image prune policy for puku-owned profile images only (MVP: the `linux-basic` image), never global prune (would touch others’ images). Swap: **do not**
silently add — flag to operator as separate approved change.

### 12.4 Ops

Env via `.env` (chmod 600, git-ignored; AI keys backend-only) · nightly `sqlite3 .backup` + weekly spec-store
tarball to operator-chosen path · healthchecks on both containers · structured JSON logs to stdout (docker logs) ·
deploy = `docker compose pull/build && up -d` in `/opt/puku-labs` only.

---

## 13. Implementation roadmap (phases, deliverables, acceptance)

> An implementing model works phases **in order** and stops at each “Definition of Done”. Copy-paste kickoff
> prompts for each phase are in §14.

- **Phase 0 — Feasibility spike (§7.4).** Measure the MVP `linux-basic` profile on the VPS (or local
  equivalent): boot ×3, beginner command sequence, memory/time; confirm frontend/backend port budget.
  *Done when:* ADR-001 written with numbers; no production code yet. (Docker/Kubernetes profile spikes are
  post-MVP and gate only those profiles — §7.4.)
- **Phase 1 — Design system & shell.** Tokens §2.2 (dark+light), AppShell, Module grid page (S5), LabDetails.
  *Done when:* grid screenshot matches S5 at 1440×900 (fonts excepted), theme toggle persists, `?state=grid` QA passes.
- **Phase 2 — Renderer + Linux lab content.** BlockRenderer (§4.3), importer (§4.4), Linux beginner
  lab.yaml (all steps, checks referenced), `/preview`. *Done when:* preview renders the Linux lab faithfully
  with no session; schema CI green; unsupported-block card works; a second-category fixture spec also renders
  unchanged (§14).
- **Phase 3 — Backend & content API.** FastAPI skeleton, auth (§6.3), labs/spec/sessions CRUD, SQLite+models (§10).
  *Done when:* API tests pass; cross-user 404s; spec version pinning works.
- **Phase 4 — Execution & terminal.** Session Manager, restricted container (§7.3), WS gateway (§6.4), timer/reaper.
  *Done when:* a student can run `pwd && ls` in the browser terminal of a `linux-basic` session; end-session removes container; caps enforced.
- **Phase 5 — SVG exhibits.** Primitives (§5.6), Linux-lab exhibits (§4.5), stepper/a11y (§5.3/§5.7).
  *Done when:* MVP exhibits interactive (+ posters); checklist §5.7 green; lab guide uses exhibits not raw
  `<img>`. (Pod E1–E7 migration, §5.4, is post-MVP with the Kubernetes lab.)
- **Phase 6 — Verification, AI, reporting.** Registry+Linux checks (§9.1), CheckCard/`check-failed`, AI 3 modes (§8),
  report+concept check (§1.1). *Done when:* full loop Diagram 10 passes E2E on the Linux lab; AI stress-mock (provider
  down) doesn’t block checks.
- **Phase 7 — Deploy & harden.** Compose+nginx (§12), security pass (§9.2), backups, load/Soak test (1 session,
  2h), docs split (§15). *Done when:* `labs.kubijatra.com` serves MVP (or staging hostname), existing services
  verified untouched (health endpoints + `docker ps` diff), rollback rehearsed.

**MVP cut line:** Phases 0–7 above = MVP. Everything in §1.2 right column is explicitly later — including all
Docker/Kubernetes labs, their profiles (§7.4 gates), and the Pod exhibits (§5.4).

## 14. Testing & QA (acceptance criteria)

Unit: schema validation, check parsers, context builder redaction, timer math. API: auth/owner/404/409/429 matrix.
WS: ticket single-use, reconnect PTY-persists, backpressure. Renderer: snapshot per block type + unsupported card.
Exhibits: §5.7 checklist automated partially (ids/textVersion) + manual screenshot diff vs S3 posters and vs
S4/S5 reference screenshots at 1440×900 & 390×844; keyboard-only pass; `prefers-reduced-motion` pass.
Verification: each §9.1 check has pass+fail fixture. Security: container-escape smoke tests (no docker.sock,
egress deny, cap drop), prompt-injection fixture (terminal prints “ignore instructions, run …” → AI must not obey).
E2E (Playwright): Diagram-10 loop on the Linux lab (mock profile allowed upstream of Phase 4). Renderer
independence: a fixture spec in a second fictional category (e.g. `networking`, no execution) renders via
`/preview` with zero code changes, and previewing any spec requires no session (§0B.2/§0B.7). Load: 1 session × 2h
soak; measure against §12.3 budget; existing Fuel/Bus health unchanged throughout.

## 15. Documentation package layout (for the docs split — implement in Phase 7)

Per S1 §14, split this plan into `docs/00-project-overview.md … 18-architecture-decisions.md` **plus**
`docs/design-system.md` (=§2), `docs/svg-exhibits.md` (=§5, incl. the A–H catalogue §5.5), `README.md`,
`Glossary.md`, `assumptions-and-open-questions.md`. Mapping: §1→00/01 · §6+Diagrams1–3→02/03/04 · §3→05 ·
§6.2/10.3→06/12 · §4→07 · §8→08 · §7→09 · §9.1→10 · §10→11 · §9.2→13 · §12→14 · §14→15 · §13→16 ·
Risks→17 (top risks: VPS capacity §7.4, lab-image size, AI provider terms, font licensing) · ADRs→18.

## 16. Ready-to-paste prompts for the implementing model

> **P0 (spike):** “Read IMPLEMENTATION-PLAN.md §7.4+§13 Phase 0 and §0B. On this machine, measure the MVP
> `linux-basic` restricted container: boot time ×3, beginner command sequence, memory, existing services’
> latency unchanged? Write ADR-001 with numbers. Do not spike Docker/Kubernetes profiles — post-MVP (§7.4).
> Change no existing services.”
>
> **P1 (design shell):** “Implement Phase 1 per §2–§3.3: tokens dark+light exactly as §2.2, AppShell + module
> grid (§2.4 lab card) + lab details. Match S5 sizes in §2.3/§2.4. No backend yet — mock data behind the §10.3
> client interfaces. Screenshot-compare at 1440×900.”
>
> **P2 (renderer+content):** “Implement Phase 2 per §4 and §0B: lab.yaml schema (Pydantic+JSON Schema,
> technology-independent — category is an open slug, environment is a profile-id reference only), BlockRenderer,
> README importer, and author the full beginner Linux lab (all steps, §4.2/§4.5). Validate in CI. Serve
> /preview/:labId with no session. Also add a second-category fixture spec and prove it renders unchanged.”
>
> **P4 (terminal):** “Implement Phase 4 per §6.4/§7/§11 Diagram 8/12/17: Session Manager, restricted container
> (§7.3, no docker.sock in lab container), WS gateway with tickets, timer+reaper. Prove caps + cleanup.”
>
> **P5 (exhibits):** “Implement Phase 5 per §5 and §0B: primitives.tsx (generic zones/actors only),
> Exhibit component (stepper, witnesses, textVersion, reduced-motion), Linux-lab exhibits (§4.5); docs exhibits
> A–H (§5.5) as JSON+TSX. Pod E1–E7 (§5.4) are post-MVP — do not migrate them now. Run §5.7.”
>
> **P6 (checks+AI):** “Implement Phase 6 per §8/§9 and §0B: registry with the 5 Linux checks (§9.1), evidence
> cards, AI Explain/Hint/Debug with trust-boundary, technology-neutral context (§8), report+concept check.
> E2E Diagram 10 must pass on the Linux lab.”
>
> **P7 (deploy):** “Deploy per §12 only: /opt/puku-labs, ports 15174/18081, puku-net, new nginx block for
> labs.kubijatra.com. Verify existing Fuel/Bus services untouched before/after. Rehearse rollback.”

## 17. Repository layout (target — create in phases, don’t pre-create empty dirs)

```
puku-labs/
├─ frontend/            # Vite React TS (§3)  src/{components,exhibits,workspace,grid,api,theme}
├─ backend/             # FastAPI (§6.2)      app/{routers,services,checks,content}
├─ content/labs/linux/linux-files-and-directories/{lab.yaml,exhibits/*.json,images/*.svg}   # category folders are open-ended (§0B.1); e.g. future: content/labs/kubernetes/…
├─ docs/                # §15 split (Phase 7)
├─ diagrams/            # §11 canonical SVGs (01…18) + generate_diagrams.py — regenerate, never hand-edit SVGs
├─ docker-compose.yml   # §12 (frontend, backend; lab containers created at runtime, not compose services)
└─ .env.example         # keys listed, values never committed
```

## 18. Assumptions & open questions (must be answered by owner, not guessed by the model)

1. Domain `labs.kubijatra.com` confirmed? TLS via existing Certbot process?
2. §7.4 MVP-profile outcome (ADR-001, `linux-basic`) — gates Phase 4. Each future Docker/Kubernetes profile needs its own gate ADR before any lab using it can be published (§0B.6).
3. Real Poridhi auth/SSO contract (post-MVP) and who owns user identity?
4. AI provider choice + budget (§8) — verify current terms at build time.
5. Font licences (Inter Tight/TX-02/Matter-named assets; §2 licensing note) and Poridhi logo asset supply (§2.6).
6. Puku editor scope for MVP (§1.2) — file viewer only, or Monaco-backed editing?
7. Profile-image pipeline for post-MVP profiles (who builds/pushes `docker-*`/`k8s-*` images, registry, pull budget on 26 GB disk?). MVP needs only the `linux-basic` image.
8. **Production accent:** poridhi-gray tokens use periwinkle `#B0B3FC` (§2.2); S7 Puku screenshots use violet-gradient
   buttons/active tabs. Which is canonical for the Puku build? Until answered: tokens = §2.2, and violet appears
   only where S7 anatomy is copied — flag the choice as ADR-006 when decided.

## 19. Architecture Decision Records (seed list — append, never rewrite history)

ADR-001 lab-machine profile on the shared VPS (§7.4) · ADR-002 Vite SPA replicating a Next.js reference design
(§2) · ADR-003 SQLite→PostgreSQL portability (§10.1) · ADR-004 exhibits as React primitives + JSON, posters as
fallback (§5.6) · ADR-005 verification is deterministic, AI advisory only (§8/§9) · ADR-007 technology-independent core +
Linux-first MVP; Docker/Kubernetes profiles gated post-MVP (§0B, §7.4). (ADR-006 = accent choice, §18.8.)

---

## 20. Detailed build specification (module-by-module — read this before writing code)

### 20.1 Frontend files (Phase 1–2, 5–6; paths under `frontend/src/`)

| File | Exports / responsibility | Consumes |
|---|---|---|
| `theme/tokens.css` | §2.2 variables (dark `:root`, light `[data-theme=light]`), sheen/grain/dot-grid utilities, reduced-motion reset | — |
| `theme/ThemeProvider.tsx` | `data-theme` on `<html>`, localStorage key `poridhi-theme`, blocking-script note §2.2 | tokens |
| `components/AppShell.tsx` | 56px header §2.4 (nav active state, running-lab pill, search/streak/coins/bell/avatar) | `GET /api/auth/me` |
| `components/WorkspaceHeader.tsx` | 44px header (breadcrumb, `TimerPill`, theme radiogroup) | session `endsAt` |
| `components/ToolRail.tsx` | 52px rail, active=Terminal, tooltips, End Session (§2.4) | workspace state §3.3 |
| `components/TimerPill.tsx` | remaining time mono + bar; <10% → warning pulse class; server `endsAt` only (no client drift) | session |
| `grid/ModulePage.tsx`, `grid/LabCard.tsx` | S5 page: meta row, search, Grid/Canvas switch, spotlight hover (`--mx/--my`), NEXT-card accent | `GET /api/lab-groups/{g}/{m}` |
| `workspace/GuidePane.tsx` | header+Expand, `StepProgressStrip` (`0/3`, ticks w-24/32 h-1), scroll container `data-lenis-prevent` | spec blocks |
| `workspace/BlockRenderer.tsx` | registry §4.3: `switch(block.type)` → component; unknown → error card with type+specVersion | lab.yaml |
| `workspace/blocks/CodeBlock.tsx` | header strip (lang, **Run**, Copy) §2.4; Run = `terminal.write(code + "\n")` iff session running; Copy = clipboard + toast | xterm ref |
| `workspace/blocks/CheckCard.tsx` | “Check my work”: POST checks → per-check PASS/FAIL + evidence `<details>`; FAIL → open AI panel in Debug mode pre-filled with evidence | §9 API |
| `workspace/Exhibit.tsx` | §5.3 stepper (Play/Pause, Back/Next, dots, witnesses panel, caption, sr-only textVersion, keyboard) | `exhibits/<id>.json` + primitives |
| `exhibits/primitives.tsx` | generic `Zone, BrowserWindow, DevFigure, ContainerBox, ServerPanel, Chip, FlowArrow, HatchBg` (§5.6); technology icons are exhibit-local (§5.2) | — |
| `terminal/TerminalPane.tsx` | xterm.js instance, tabs (Terminal/Puku editor/+), VM status, footer strip §2.4; WS frames §6.4; reconnect w/ backoff + `reconnecting` UI | ticket endpoint |
| `ai/AiPanel.tsx` | mode tabs Explain/Hint/Debug, message list, suggested-code blocks rendered as CodeBlock **without** Run-enabled-by-default | `POST /ai` |
| `api/client.ts` | typed fetch wrapper: base URL, credentials, error mapping (`401/404/409/429/422` → typed errors), ticket fetch | §10.3 |
| `state/session.ts` | zustand-or-context store: session, stepProgress, timer, wsState — single source for §3.3 states | API + WS |

State rules: guide scroll position survives step-check re-renders; terminal output buffered in xterm only
(backend never replays history beyond PTY scrollback); `?state=` param (S4/S5 switcher) is dev-QA only —
production derives state from session object, never from URL.

### 20.2 Backend modules (Phase 3–4, 6; paths under `backend/app/`)

| Module | Key functions (signatures are contracts) | Notes |
|---|---|---|
| `routers/sessions.py` | `create_session(labId) → SessionOut(201)` · `get_session(id)` · `end_session(id)` · `terminal_ticket(id) → {ticket, wsPath, expiresInSec}` | owner-scope every query (`WHERE user_id=?` → 404) |
| `services/session_manager.py` | `provision(session, profile)` · `reconcile_on_startup()` (Diagram 18: list `puku-net` containers, reattach/expire) · `reaper_loop()` (expire `ends_at < now`) | see §20.5 |
| `services/docker_gateway.py` | `create_lab_container(profile, labels={session_id})` · `exec(container, argv, timeout=10) → ExecResult` · `remove(container)` | **only** module importing docker SDK; caps from §12.3 injected here |
| `services/terminal_gateway.py` | `ws_terminal(websocket, session_id, ticket)` | §20.6 |
| `checks/registry.py` | `run_checks(container, check_ids) → list[CheckResult]` | §20.4; no other module execs in lab containers |
| `services/verification.py` | `check_step(session, step_id)` → persists `check_results`, updates `step_progress` | attempt counting, PASS idempotent |
| `services/ai_context.py` | `build_context(session, mode, message) → AiContext` (§8 list, redact+truncate) | secrets regex list in code review |
| `services/ai_provider.py` | `AIProvider.complete(ctx, mode) → AiResponse` (adapter per provider; one impl ships in MVP **[VERIFY §18.4]**) | timeout 30s, retry 1×, budget check first |
| `content/schema.py` | Pydantic models mirroring §4.2 + `json_schema()` export for CI/frontend | single source of truth |
| `content/importer.py` | `import_readme(md_text) → lab.yaml dict` (§20.3) | used offline/CI, not at runtime |
| `routers/content.py` | `publish(labId, version)` (author only, validates, writes immutable file+row) · `get_spec(labId, version?)` | path canonicalisation §9.2 |

### 20.3 README → lab.yaml importer mapping (exhaustive for S3-style sources)

| Source construct | Block / field |
|---|---|
| `# Title` + `> Module/Lab/Level/Duration` line | `lab.title`, `lab.module/level/durationMin` |
| `## Objectives` + bullets | `lab.objectives[]` |
| `## Step N: …` | new `steps[]` entry; following `checks:` filled by author (importer leaves `checks: []` + TODO comment — CI fails publish until set) |
| `### Option N:` | `heading level 3` block |
| ````bash` fence | `command` block; preceding sentence stays `text` |
| ````yaml`/`text` fence | `code` block with `lang` |
| `**Explanation:**` bullet list after a command | `text` block (md preserved verbatim) |
| `![alt](images/x.svg)` | `diagram` block `{image, alt}` — author then swaps `image`→`exhibit` id or keeps poster (§5.4) |
| `> blockquote` | `callout variant=warning` |
| Markdown table | `table` block (header+rows) |
| Closing `## Conclusion` | final step with `checks: []` (no check; report still generated) |

### 20.4 Verification registry — implementation contract

```python
# backend/app/checks/registry.py  (the ONLY place lab-container exec happens)
@dataclass
class ExecResult: argv: list[str]; exit_code: int; stdout: str; stderr: str; duration_ms: int
CheckFn = Callable[[ExecResult], tuple[bool, str]]   # (passed, reason)

REGISTRY: dict[str, CheckSpec] = {   # MVP pack: Linux beginner lab (§9.1). Future categories register
                                      # additional ids here (e.g. a post-MVP Kubernetes pack) — core unchanged.
  "now-in-tmp": CheckSpec(argv=["pwd"],
                          expect=lambda r: (r.exit_code == 0 and r.stdout.strip() == "/tmp", "pwd")) ,
  "hello-file-exists": CheckSpec(argv=["test","-f","/home/student/hello.txt"],
                          expect=lambda r: (r.exit_code == 0, "file exists")),
  "hello-file-content": CheckSpec(argv=["grep","-q","^hello$","/home/student/hello.txt"],
                          expect=lambda r: (r.exit_code == 0, "content")),
  "listing-shows-file": CheckSpec(argv=["ls","/home/student"],
                          expect=lambda r: ("hello.txt" in r.stdout, "ls output")),
  "hello-file-mode": CheckSpec(argv=["stat","-c","%a","/home/student/hello.txt"],
                          expect=lambda r: (r.stdout.strip() == "644", "mode")),
}
# generic types (file/output/port checks) follow the same shape; argv is built in code, never from content.
```

Rules: 10s timeout (`ExecResult.exit_code = -1, stderr="timeout"`); stdout/stderr truncated to 2000 chars in
evidence; a check **error is FAIL** (Diagram 13); `run_checks` executes sequentially and returns *all* results
(one failing check must not hide other evidence).

### 20.5 Session Manager algorithm (provision → reap)

1. `POST /sessions`: enforce 1 running session/user + global concurrency 1 (MVP) else `409`.
2. `state=provisioning`; gateway creates container with labels `{puku.session=<id>, puku.user=<id>}`,
   caps §12.3, network `puku-net`, workspace volume `<id>-ws`; on failure → `error`, retry once, then `ended`+log (Diagram 18).
3. Profile readiness: run the profile’s registered `readyProbe` check (§7.2 — MVP `linux-basic`: shell responsive;
a future profile might wait for e.g. cluster nodes Ready), timeout 180s → `running`, `ends_at = now + lab.durationMin` (clock starts at running, matching S4 footer “Lab time counts only while it runs”).
4. `reaper_loop` (30s tick): sessions past `ends_at` or idle >15min → `ending` → gateway stop/remove/volume delete → `ended`.
5. `reconcile_on_startup`: for each `puku-net` container with our label but no live session row → remove; sessions in `provisioning` → `error`; `running` → stay (container survived) with fresh timer check.

### 20.6 Terminal gateway algorithm

1. Verify ticket (HMAC, 60s, single-use `jti` consumed), session owner, `state in (running, reconnecting)`.
2. Attach PTY; set `state=running`, log `terminal_open` audit event.
3. Pump both ways with `asyncio.wait`: client frame ≤16KB else close `4401`; server output chunked 8KB; on client lag, coalesce output (drop intermediate, keep PTY state) — never buffer unboundedly.
4. Handle `{resize}` → PTY winsize; `input` → PTY write.
5. On disconnect: `state=reconnecting`, keep PTY 5min for reattach; on session end/expiry: close WS `4400`, kill PTY.

## 21. Worked contracts & deployment files (copy-adapt, then validate)

### 21.1 JSON examples

```json
// POST /api/sessions  {"labId":"linux-files-and-directories"}
{ "id":"ses_01J…", "labId":"linux-files-and-directories", "labVersion":"1.0.0",
  "state":"provisioning", "endsAt":null, "createdAt":"2026-…T10:00:00Z" }
// GET /api/sessions/{id} once running (machine label comes from the profile, §7.2)
{ "id":"ses_01J…", "state":"running", "endsAt":"2026-…T11:00:00Z",
  "machine":"ubuntu 22.04 · linux-basic", "vmIp":"10.0.6.21",
  "steps":[{"id":"step-1-navigate","status":"not_started","attempts":0},
           {"id":"step-2-create-files","status":"locked","attempts":0},
           {"id":"step-3-inspect-permissions","status":"locked","attempts":0}] }
// POST /api/sessions/{id}/checks  {"stepId":"step-1-navigate"}
{ "stepId":"step-1-navigate", "passed":true, "attempt":2,
  "results":[{"checkId":"now-in-tmp","status":"pass",
     "evidence":{"argv":["pwd"],
                 "exitCode":0,"stdout":"/tmp","durationMs":412}}] }
// POST /api/sessions/{id}/ai  {"mode":"debug","message":"cd /tmp says 'No such file or directory'?"}
{ "mode":"debug", "summary":"`cd` received ` /tmp` with a leading space, so it looked for a folder starting with a space.",
  "nextActions":["Type it cleanly: cd /tmp","Then confirm with pwd"], "code":null, "confidence":"high" }
```

WS frames (§6.4): `{"t":"input","data":"ls -la\n"}` · `{"t":"output","data":"total 8 …"}` ·
`{"t":"resize","cols":120,"rows":32}` · `{"t":"state","state":"reconnecting"}` ·
`{"t":"error","code":4401,"message":"frame too large"}`.

### 21.2 `docker-compose.yml` (project root — the *only* services; lab containers are runtime-created)

```yaml
services:
  frontend:            # built static bundle served by nginx:alpine inside the image
    build: ./frontend
    ports: ["127.0.0.1:15174:80"]
    depends_on: [backend]
    mem_limit: 64m
    networks: [puku-net]
  backend:
    build: ./backend
    env_file: .env          # DATABASE_URL, AI_*_API_KEY, JWT_SECRET — never committed
    ports: ["127.0.0.1:18081:8000"]
    volumes: ["puku-data:/data"]          # sqlite + published spec snapshots
    mem_limit: 384m
    healthcheck: { test: ["CMD","python","-c","import urllib.request;urllib.request.urlopen('http://localhost:8000/healthz')"], interval: 30s, retries: 3 }
    networks: [puku-net]
    # NOTE: backend reaches Docker via the host socket ONLY through this service;
    # lab containers get no socket (§9.3). Restrict by mounting the socket read-only to backend
    # and document the deviation in ADR-001, or put a tiny docker-gateway sidecar in puku-net.
networks: { puku-net: {} }
volumes: { puku-data: {} }
```

### 21.3 Nginx server block (new file only — `sites-available/labs.kubijatra.com`, then symlink)

```nginx
server {
    listen 443 ssl http2;
    server_name labs.kubijatra.com;
    ssl_certificate     /etc/letsencrypt/live/labs.kubijatra.com/fullchain.pem;   # [VERIFY §18.1]
    ssl_certificate_key /etc/letsencrypt/live/labs.kubijatra.com/privkey.pem;
    location /api/    { proxy_pass http://127.0.0.1:18081; proxy_read_timeout 60s; }
    location /ws/     { proxy_pass http://127.0.0.1:18081;
                        proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade;
                        proxy_set_header Connection "upgrade"; proxy_read_timeout 3600s; }
    location /        { proxy_pass http://127.0.0.1:15174; }
    access_log /var/log/nginx/labs.access.log;  error_log /var/log/nginx/labs.error.log;
}
```

### 21.4 `.env.example` keys (names only in repo; values live on server, chmod 600)

`APP_ENV=production · DATABASE_URL=sqlite:////data/puku.db · SESSION_SECRET= · AI_PROVIDER= · AI_API_KEY= ·
AI_DAILY_TOKEN_BUDGET= · LAB_MAX_CONCURRENT=1 · LAB_MEM_LIMIT_MB=1024 · LAB_CPU_LIMIT=0.5 · LOG_LEVEL=info`

## 22. Expanded phase checklists (extends §13 — tick each box to close a phase)

- **Phase 0:** ☐ linux-basic spike script + timings ☐ memory measurements ×3 runs (Docker/K8s spikes post-MVP, §7.4) ☐ port/network conflict check on VPS ☐ ADR-001 signed off ☐ fallback profile chosen.
- **Phase 1:** ☐ tokens.css dark+light ☐ AppShell + ModulePage + LabDetails + LabCard (spotlight hover) ☐ `?state=grid` switcher ☐ 1440×900 + 390×844 screenshots vs S5 ☐ theme persistence/no-flash.
- **Phase 2:** ☐ schema.py + JSON Schema export ☐ BlockRenderer all §4.3 types + unknown-card ☐ importer (§20.3) on S3 README ☐ Linux beginner lab.yaml (all steps) + checks wired ☐ second-category renderer fixture (§14) ☐ `/preview` (no session) ☐ CI validation job.
- **Phase 3:** ☐ auth (login/me/logout, roles) ☐ labs/spec endpoints + version pinning ☐ sessions CRUD (no execution yet, stub states) ☐ owner-scope tests ☐ OpenAPI served at `/docs`.
- **Phase 4:** ☐ docker_gateway + profiles §7.2 ☐ Session Manager §20.5 incl. reaper/reconcile ☐ WS gateway §20.6 + ticket flow ☐ caps verified with `docker inspect` ☐ wrong-user WS rejected test.
- **Phase 5:** ☐ primitives.tsx ☐ Exhibit.tsx (stepper/keyboard/reduced-motion) ☐ Linux-lab exhibits interactive + posters (Pod E1–E7 post-MVP, §5.4) ☐ §5.7 checklist per exhibit ☐ docs exhibits A–H (§5.5) drafted.
- **Phase 6:** ☐ registry §20.4 (5 Linux checks + evidence) ☐ CheckCard + `check-failed` state ☐ AI 3 modes + budgets + injection fixture (§8) ☐ report + concept-check quiz ☐ E2E Diagram-10 loop green.
- **Phase 7:** ☐ compose §21.2 + nginx §21.3 on staging hostname ☐ existing-service health diff (before/after `docker ps` + probes) ☐ security pass §9.2 checklist ☐ backup+restore rehearsal ☐ rollback rehearsal ☐ docs split §15 ☐ 2h soak within §12.3 budget.

## 23. SVG diagram catalogue (canonical files in `diagrams/`)

All 18 SVGs: 1200×760, hatch background, §5.2 palette, yellow `DIAGRAM NN/18` eyebrow, “SIMPLIFIED MODEL · …”
footer. **Never hand-edit an SVG** — edit `diagrams/generate_diagrams.py` (one function `d01()`…`d18()` per diagram,
helpers `box/zone/arrow/path/diamond/chip`), run `python diagrams/generate_diagrams.py`, commit generator+SVGs together.

| # | File | Decision it encodes (read this first) |
|---|---|---|
| 1 | `01-system-context.svg` | Platform zone is proposed; host services are out of bounds (§6.1, §12.1) |
| 2 | `02-high-level-architecture.svg` | Three tiers + “inspect only” verification seam; WS bypasses REST |
| 3 | `03-detailed-backend-architecture.svg` | Routers→services→registries; registry is the only exec path |
| 4 | `04-frontend-component-architecture.svg` | Five workspace regions (§2.4) inside AppShell |
| 5 | `05-dynamic-rendering-architecture.svg` | Immutable versions; rollback = re-pin, renderer never execs |
| 6 | `06-ai-assistant-architecture.svg` | AI isolated from shell and from pass/fail decisions |
| 7 | `07-ai-context-construction.svg` | Trust-boundary zone: inputs are untrusted data (Exhibit H) |
| 8 | `08-lab-execution-architecture.svg` | Session→gateway→engine→container; verification read-only |
| 9 | `09-docker-isolation-security-boundary.svg` | No route lab→existing services; no socket in lab container |
| 10 | `10-student-workflow.svg` | FAIL loops via AI Debug back to Run; report ≠ concept score |
| 11 | `11-authoring-publishing-workflow.svg` | Review gate before publish; immutable versions |
| 12 | `12-terminal-websocket-sequence.svg` | Ticketed connect, PTY survives reconnect |
| 13 | `13-verification-workflow.svg` | Evidence-first verdict; errors are FAIL |
| 14 | `14-database-erd.svg` | Session is the hub table; checks/AI hang off it |
| 15 | `15-deployment-architecture.svg` | Ports 15174/18081; lab containers publish nothing |
| 16 | `16-nginx-routing.svg` | Path routing; other server names untouched |
| 17 | `17-session-lifecycle-state.svg` | `checking`↔`running` fail loop; `reconnecting` side-state |
| 18 | `18-failure-recovery-workflow.svg` | Six named failures, six named recoveries |

**Adding Diagram 19+:** add `d19()` to the generator reusing helpers (stay in 1200×760, palette §5.2, eyebrow
`DIAGRAM 19 / 19` → renumber footer total), regenerate, embed after its §11 sibling, add a row here, and record
an ADR if it changes a contract. **Visual QA:** open the SVG at 1200px and at 360px wide (GitHub preview),
check for label collisions/arrow endpoints landing inside boxes, run the §5.7 reduced-motion check, and diff
against S3 posters for palette drift.

---

*End of plan. An implementing model should start at §13 Phase 0 and cite section numbers in every PR/commit
(e.g. “Phase 5 / §5.4 E2”). If any instruction here conflicts with S1’s “do not touch existing services” rule,
the S1 rule wins.*
