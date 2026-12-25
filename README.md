# Puku Interactive Learning Hub — Complete Project README

> **Purpose of this file.** One self-contained, implementation-grade description of the whole MVP as it exists
> in this repository. A new engineer (or a new AI model) should be able to read this file
> top-to-bottom and understand **what the product is, what every screen looks like, how every subsystem is
> wired, what the API and data model are, how it is deployed, and what is still open** — without opening any
> other document.
>
> **Read order.** §0A (interface + diagram gallery) → §1 (product) → §2–§3 (frontend) → §4–§5 (content +
> exhibits) → §6–§12 (backend, terminal, execution, AI, verification, data, API) → §13–§15 (diagrams,
> deployment, testing) → §16–§18 (inventory, layout, open items).
>
> **Evidence rules used throughout.** Every statement is taken from a file in this repository. Anything that
> needs a live server check is marked **[Not verified]**. Anything that is a design idea and not built is
> marked **[Proposal]**. Section references point at real files, so any claim can be checked.
>
> **Related documents.** `IMPLEMENTATION-PLAN.md` (the original blueprint) ·
> `docs/system-design-and-interview-guide.md` (workflows, scaling, security, 35 Q&A) ·
> `docs/vps-configuration.md` (VPS baseline + current contract) · `docs/vps-important-commands.md` (ops
> cheat-sheet) · `docs/05-deployment-and-adr.md` + `docs/18-architecture-decisions.md` (ADRs).

---

## 0A. Interface & diagrams — visual gallery (read this first)

Everything visual lives here: the two production reference screenshots (§0A.1) and all 18 system /
architecture / workflow diagrams (§0A.2). Detailed analysis of each screen is in §2.7; the editable Mermaid
source for every diagram is in §13.

**Colour key (all diagrams):** accent `#B0B3FC` = platform/frontend · success `#94C7A0` = backend/healthy ·
warning `#E8B187` = caution/provisioning · danger `#FF9198` = forbidden/failure.

### 0A.1 Interface — reference screenshots

![Reference S7a — Lab Groups grid: Puku header (Home / Lab groups / Progress / Leaderboard), running-lab pill, search, five lab cards with logo wordmark banners, MODULES sidebar](92e5d46d-f7d4-4d4f-bde9-2ada109fba02.webp)

*S7a — Lab groups / module page. Implemented by `frontend/src/grid/LabGroupsPage.tsx` and
`frontend/src/grid/ModulePage.tsx`: module cards with a logo + wordmark banner, a `MODULES` sidebar card with
`completed/total`, a meta row (`N labs`, progress bar, `x of y labs`, machine time), a Grid/Canvas segmented
control and a search field. Card banner = `ModuleLogo` + wordmark; the accent action is `Start lab` on the
first (NEXT) card.*

![Reference S7b — Lab workspace three columns: Lab guide with exhibit and Verification Status card, Terminal, docked Puku AI Assistant panel with Explain/Hint/Debug tabs](75e6dbdd-04e9-4444-bcb2-3fdaa59a04ba.webp)

*S7b — Lab workspace. Implemented by `frontend/src/workspace/LabWorkspace.tsx`: **three columns** —
Lab guide | Terminal (+ Puku editor tab) | docked **Puku AI Assistant**. Header carries the breadcrumb,
`TimerPill` and the theme switch; a session banner shows the live state and session id; the tool rail carries
guide toggle, terminal, editor, AI toggle and End session. The guide renders one continuous document with a
progress strip (`passed/total` + step ticks) and a per-step **Verification Status** card (`Not Started` /
`In Progress` / `Verification Passed` / `Check Failed` / `Reading step`) with a Verify button, an
`Objectives & Commands` list and expandable evidence rows.*

### 0A.2 Diagrams — system design, architecture & workflows (18 SVGs)

`python diagrams/generate_diagrams.py` regenerates every file below — never hand-edit an SVG.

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

![Diagram 11 — Authoring and publishing workflow](diagrams/11-authoring-publishing-workflow.svg)

**Diagram 12 · Terminal WebSocket sequence** — `diagrams/12-terminal-websocket-sequence.svg`

![Diagram 12 — Terminal WebSocket sequence](diagrams/12-terminal-websocket-sequence.svg)

**Diagram 13 · Verification engine workflow** — `diagrams/13-verification-workflow.svg`

![Diagram 13 — Verification workflow](diagrams/13-verification-workflow.svg)

**Diagram 14 · Database ERD** — `diagrams/14-database-erd.svg`

![Diagram 14 — Database ERD](diagrams/14-database-erd.svg)

**Diagram 15 · Deployment architecture** — `diagrams/15-deployment-architecture.svg`

![Diagram 15 — Deployment architecture](diagrams/15-deployment-architecture.svg)

**Diagram 16 · Nginx reverse-proxy routing** — `diagrams/16-nginx-routing.svg`

![Diagram 16 — Nginx routing](diagrams/16-nginx-routing.svg)

**Diagram 17 · Session lifecycle states** — `diagrams/17-session-lifecycle-state.svg`

![Diagram 17 — Session lifecycle state](diagrams/17-session-lifecycle-state.svg)

**Diagram 18 · Failure handling & recovery** — `diagrams/18-failure-recovery-workflow.svg`

![Diagram 18 — Failure handling and recovery](diagrams/18-failure-recovery-workflow.svg)

---

## 1. Product overview, scope and MVP boundary

### 1.1 What the product is

A technology-independent interactive learning platform. The student loop (matches Diagram 10):

1. **Select** a lab from the module grid (`/app/lab-groups` → `/app/lab-groups/:group/:module`).
2. **Activate** a fresh, isolated lab machine — one restricted container per session.
3. **Follow the guide** (left pane) and **run** commands in the browser terminal (middle pane).
4. **Check my work** — the verification engine inspects the *real* container and returns per-check evidence.
5. On failure: **AI Debug** reads the real terminal tail plus the last check evidence → the student retries.
6. On completion: **Lab report** (per-step status, attempts, time) plus a separate **concept check** quiz.
   Completion ≠ understanding.

### 1.2 Scope

| Capability | Status in this repository |
|---|---|
| Module grid + lab details + landing page | ✅ `grid/`, `home/` |
| Lab workspace: guide + terminal + editor tab + docked AI panel | ✅ `workspace/`, `terminal/` |
| Dynamic content rendering from versioned YAML specs, all categories | ✅ `workspace/BlockRenderer.tsx`, `backend/app/content/schema.py` |
| Lab content | ✅ 26 labs across 5 modules (§16) |
| Per-session restricted lab environment via server-side profiles | ✅ `linux-basic` + `docker-basic` (§8.2) |
| Verification engine, allow-listed checks only | ✅ `backend/app/checks/registry.py` |
| AI assistant Explain / Hint / Debug | ✅ local provider + HTTP provider chain (§10) |
| Progress, lab report, concept check, leaderboard | ✅ `progress/`, `report/` |
| Interactive SVG exhibits | ✅ 3 Linux exhibits + per-step animated SVG diagrams (§5) |
| Admin panel: DB-backed content, modules, users, imports, assets | ✅ `admin/AdminPage.tsx`, `routers/content.py` |
| Auth | ✅ local accounts behind signed cookies; real SSO is post-MVP (§7) |
| One concurrent lab session | ✅ server-enforced, `LAB_MAX_CONCURRENT=1` |
| Multiple concurrent sessions / per-lab VMs / Kubernetes | ⏸ post-MVP, see `docs/system-design-and-interview-guide.md` §14 |

### 1.3 Personas

Student · Lab author (YAML or Markdown) · Admin/operator (VPS + `/admin`).

### 1.4 Non-negotiables (carried from the plan, enforced in code)

- **No arbitrary shell/Python from lab content.** Content references check **ids**; argv and expectations live
  in `backend/app/checks/registry.py`.
- **AI is advisory.** Only the registry can pass a step (ADR-005).
- **Lab containers get no Docker socket, no published ports, no host bind mounts**, read-only rootfs, capability
  drop ALL, resource caps.
- **Environment profiles are server-side.** Content declares `environment.profile: <id>` only.
- **One concurrent lab session** in the MVP, enforced server-side (409 otherwise).
- **Never touch the neighbouring VPS services** and never run a global Docker prune.

---

## 2. Frontend design system

Stack: **React 18 + TypeScript + Vite 5 + react-router-dom 6 + xterm.js 5** (`frontend/package.json`).
No CSS framework — hand-written CSS with design tokens.

### 2.1 Design principles

- Dark-first, warm-neutral greys; accent is a soft periwinkle; success mint, warning peach, danger soft red.
- Sharp corners: app radius 2 px, controls 4 px, figures 6 px, SVG nested zones 14 px.
- Hairline borders, subtle top sheen on primary buttons, dot-grid backdrop on empty/404 states.
- Motion: `--ease-out-soft: cubic-bezier(.22,1,.36,1)`, 150–320 ms; cards reveal with `rise`
  (opacity + `translateY(14px)`); a global `prefers-reduced-motion` reset kills all animation.
- Mono font for numbers, timers, code and micro-labels (`tabular-nums`); `.micro` is 11 px uppercase with
  `letter-spacing: .1em`.
- Accessibility is part of the look: `:focus-visible` accent outline, `::selection` accent, `.sr-only`
  helpers, skip-link in `AppShell`, `aria-live` regions for toasts and state, `role="tablist"`/`radiogroup`
  where appropriate.

### 2.2 Colour tokens (`frontend/src/theme/tokens.css`)

Dark is the default (`:root, [data-theme='dark']`), light overrides via `[data-theme='light']`.

| Token | Dark | Light | Use |
|---|---|---|---|
| `--c-frame` | `#080907` | `#e7e7e0` | outer page frame |
| `--c-window` | `#0f100e` | `#fbfbf8` | app window / workspace |
| `--c-card` | `#171815` | `#ffffff` | cards, buttons |
| `--c-raised` | `#1c1d1a` | `#f4f4ef` | hover / raised surface |
| `--c-terminal` | `#0b0c0a` | `#f3f3ee` | terminal + code surface |
| `--c-page` | `#151614` | `#fbfbf8` | page background |
| `--c-line` / `--c-line-soft` / `--c-line-strong` | `#24261f` / `#1c1e19` / `#34362e` | `#d8d9d0` / `#e5e6de` / `#b9bbb0` | borders |
| `--c-ink` / `-2` / `-3` / `-4` | `#eeeee5` / `#c8cbbe` / `#9da193` / `#8d9084` | `#0f1109` / `#33362d` / `#4b4f45` / `#5a5e53` | text ramp |
| `--c-accent` / `--c-accent-hover` / `--c-on-accent` | `#b0b3fc` / `#9ea2f7` / `#242449` | `#3f45bd` / `#333aa8` / `#ffffff` | primary action |
| `--c-success` / `--c-warning` / `--c-danger` | `#94c7a0` / `#e8b187` / `#ff9198` | `#17612f` / `#7d4109` / `#a3101f` | status |

Shape + type tokens: `--r-app: 2px`, `--r-control: 4px`, `--r-figure: 6px`, `--r-art: 14px`;
`--font-sans: Inter, Inter Tight, system-ui…`, `--font-display: Inter Tight…`,
`--font-mono: TX-02, JetBrains Mono, ui-monospace…`.

**Theme persistence.** `frontend/index.html` runs a blocking script before first paint that reads
`localStorage['poridhi-theme']` (falling back to `prefers-color-scheme`) and sets `<html data-theme>` plus
`<meta name="theme-color">` — no flash. `theme/ThemeProvider.tsx` keeps React in sync and exposes
`useTheme()` (`theme`, `setTheme`, `toggle`).

> Note: the light-theme values in `tokens.css` differ from the original plan's §2.2 (deeper indigo accent,
> stronger lines). The shipped file is the source of truth; ADR-006 (production accent) is still open.

### 2.3 Typography

| Role | Size / line | Weight |
|---|---|---|
| Body | 14 / 23 | 400, `--c-ink-2` |
| Page `<h1>` (`.page-title`) | 26/32 → 32/38 | 500, tracking −0.025em |
| Guide `<h1>` | 24/30 → 28/34 | 600, tracking −0.02em |
| Guide `<h2>` (bottom border) | 19 / 24 | 600 |
| Guide `<h3>` | 16 / 22 | 600 |
| Inline code | mono 13 | accent colour (dark) |
| Code block body | mono 13 / 20 | `--c-ink` on `--c-terminal` |
| Nav / button text | 13 / 16 | 400–500 |
| Micro / meta | mono 11 / 14 | uppercase, tracking .1em |

### 2.4 Component anatomy (as implemented)

**App header** (`components/AppShell.tsx`, 56 px, sticky): brand (`/logos/puku.svg` + `Puku Labs`) → nav
(Home, Lab groups, Progress, Leaderboard, and **Admin** only for `admin`/`author`) → right cluster
(search button, streak `3`, XP `1,240`, theme toggle, bell with badge, avatar menu with email, role chip,
My progress, Leaderboard, Admin panel, Sign out). Mobile menu closes on route change.

**Lab workspace** (`workspace/LabWorkspace.tsx`):

| Region | Component | Anatomy |
|---|---|---|
| Header (44 px) | inline in `LabWorkspace` | back link, breadcrumb `Puku Lab · <category> / <title>`, `TimerPill`, theme radiogroup |
| Session banner | inline | status dot (pulse when running), status text (`Environment starting…` / `environment running · <vmIp>` / `reconnecting…` / `session ended` / `environment error`), optional QA-state chip, session id |
| Tool rail (52 px) | `workspace/ToolRail.tsx` | guide toggle, load balancer (post-MVP stub), Terminal, Puku editor, cloud tray (post-MVP stub), AI toggle, spacer, **End session** |
| Guide pane | `workspace/GuidePane.tsx` | `Lab guide` bar + Expand (fullscreen), progress strip (`passed/total`, active status label, one tick per step, 100 % when passed / 45 % when failed), one scrollable document with **all** steps; `IntersectionObserver` scrollspy keeps the active step (and therefore the AI context) in sync; a passed step shows a "continue to the next step" callout |
| Terminal pane | `terminal/TerminalPane.tsx` | tab strip (Terminal / Puku editor + status), xterm surface, footer (server-provided profile label + "Lab time counts only while the environment runs") |
| Editor pane | `workspace/EditorPane.tsx` | Puku editor tab (MVP depth) |
| AI panel | `workspace/AiPanel.tsx` + `AiPanelHost.tsx` | docked third column; header + close, **Explain / Hint / Debug** tabs, chat bubbles, suggestion chips, `Ask Puku AI…` input; suggested code is labelled **"Suggested (never auto-run)"** with an explicit "Type it into the terminal" button |
| Toasts | inline | deduped, auto-dismiss 3.2 s, `role="status" aria-live="polite"` |

**Verification Status card** (`workspace/blocks/CheckCard.tsx`): `Verification Status:` + status chip with dot
(`Not Started` / `In Progress` / `Verification Passed` / `Check Failed`, or `Reading step` when the step has
zero checks) + **Verify** button (hidden for guide-only steps) → `Objectives & Commands` rows with copy
buttons → evidence block (`Attempt N · all checks passed / not passed yet`) with one `<details>` per check
showing `argv`, `exit`, `stdout`, `stderr`, duration.

**Lab card** (`grid/LabCard.tsx`): banner with `NN · NEXT` (first card), duration, `ModuleLogo` + wordmark;
body with title + level chip, stats (Steps / Lab time / Category) and actions `Details` + `Start lab`
(primary + sheen on the NEXT card). Cursor spotlight via `--mx` / `--my`.

**Module page** (`grid/ModulePage.tsx`): breadcrumbs → hero with logo eyebrow + title → meta row
(`N labs`, progress bar, `x of y labs`, machine time) → toolbar (Grid/Canvas segmented + search) →
lab grid + `MODULES` sidebar card (`completed/total` and a link per lab). Canvas view shows an explicit
"post-MVP" state.

**Lab details** (`grid/LabDetailsPage.tsx`): breadcrumbs, category chip + title, meta (`level · duration ·
steps · environment profile`), objectives, numbered step list with check counts, actions
(`Start lab`, `Preview guide`).

**Sign-in card** (`components/LoginCard.tsx`): two doors (Student / Admin) with prefilled demo credentials,
email + password, `Sign in`, `Register new account` (student only), inline error + hint. `AuthGate` wraps
every authenticated route and re-probes `/api/auth/me`.

### 2.5 Responsive behaviour

`sm` 640 · `md` 768 · `lg` 1024 · `xl` 1280. Below `lg` the workspace collapses to one pane with a
Guide/Terminal switch (`.mobile-switch`, `.hide-mobile`); the breadcrumb context and the theme switch hide on
small screens; the AI panel becomes an overlay.

### 2.6 Iconography and logos

`components/Icon.tsx` provides the inline SVG icon set (1.8–2 px stroke, 13–18 px) plus the gradient
`PukuMark`. `components/ModuleLogo.tsx` resolves a logo key with **word-boundary** matching
(`linux`, `ubuntu`, `docker`, `kubernetes`, `k8s`, `eks`, `aws`) so an AWS lab titled "… on EKS" keeps the AWS
logo, and serves `/logos/<key>.svg` locally — no remote fetches.

### 2.7 Interface deltas vs the reference screenshots

- **S7a** is implemented as `LabGroupsPage` (module cards) + `ModulePage` (lab cards + MODULES sidebar).
  The running-lab pill in the header is **not** implemented; streak/XP/bell values are static placeholders.
- **S7b** is implemented as the three-column workspace described above, including the per-step Verification
  Status card and the docked AI panel with Explain/Hint/Debug.
- **Brand variant:** shipped tokens use periwinkle `#B0B3FC` (dark) / indigo `#3f45bd` (light). The violet
  gradient in the screenshots is not implemented — ADR-006 is still open.

---

## 3. Frontend architecture

### 3.1 Routes (`frontend/src/App.tsx`)

| Route | Element | Auth |
|---|---|---|
| `/` | `HomePage` (public landing) | public |
| `/home` | redirect → `/` | — |
| `/login` | `LoginCard` | public |
| `/app` | redirect → `/app/lab-groups` | — |
| `/app/lab-groups/puku-lab-test/docker` | redirect → `…/basic-docker-concepts?state=grid` | — |
| `/app/lab-groups/puku-lab-test/linux-basics` | redirect → `…/linux?state=grid` | — |
| `/labs/:labId` | redirect → `/app/labs/:labId` | — |
| `/app/lab-groups` | `LabGroupsPage` | `AuthGate` + `AppShell` |
| `/app/lab-groups/:group/:module` | `ModulePage` | `AuthGate` + `AppShell` |
| `/app/labs/:labId` | `LabDetailsPage` | `AuthGate` + `AppShell` |
| `/app/progress` | `ProgressPage` | `AuthGate` + `AppShell` |
| `/app/leaderboard` | `LeaderboardPage` | `AuthGate` + `AppShell` |
| `/admin` | `AdminPage` | `AuthGate role="admin"` |
| `/lab/:labId` | `LabWorkspace` | `AuthGate` |
| `/lab/:labId/report` | `ReportPage` | `AuthGate` |
| `/preview/:labId` | `PreviewPage` (spec only, no session) | `AuthGate` |
| `*` | 404 with Home / Lab groups links | — |

### 3.2 Component tree (workspace)

```
LabWorkspace
├─ header (back link, breadcrumb, TimerPill, theme radiogroup)
├─ session-banner (state dot + text + session id)
├─ ws-body
│   ├─ ToolRail (guide toggle, terminal, editor, AI toggle, End session)
│   └─ panes
│       ├─ mobile-switch (Guide | Terminal)
│       ├─ GuidePane
│       │   ├─ pane-bar (Expand → fullscreen)
│       │   ├─ progress-strip (passed/total + step ticks)
│       │   └─ guide-scroll → per step: h2 + BlockRenderer…
│       │       └─ BlockRenderer registry: heading · text · list · command · code · output
│       │                        · callout · table · image/diagram(exhibit) · quiz · checkCard
│       ├─ right-pane
│       │   ├─ tab-strip (Terminal | Puku editor + status)
│       │   ├─ TerminalPane (xterm.js ↔ WebSocket) | EditorPane
│       │   └─ pane-footer (profile label)
│       └─ AiPanelHost → AiPanel (Explain/Hint/Debug)
└─ toast-region (aria-live)
```

Grid side: `AppShell` → `LabGroupsPage` / `ModulePage` (`LabCard[]` + MODULES sidebar) / `LabDetailsPage`.

### 3.3 State machines

**Session lifecycle (backend truth, Diagram 17).** `requested → provisioning → running ⇄ reconnecting →
checking → passed|failed → ending → ended|expired|error`.

**Workspace UI states derived in `LabWorkspace`.** `Environment starting…` (requested/provisioning),
`environment running · <vmIp>` (running), `reconnecting…` (session reconnecting or WS reconnecting),
`session ended` (ended/expired), `environment error` (error), `idle` otherwise. The `?state=` query parameter
is a dev-QA override only; production derives state from the session object.

**Terminal states (`TerminalPane`).** `idle → connecting → open`, with `reconnecting` on failure and
exponential backoff (0.5 s → 8 s, max 5 retries). 4401/4409/4500 are terminal for the socket.

**Step statuses.** `not_started`, `locked`, `in_progress`, `passed`, `failed` (frontend type
`SessionStep`); the guide strip renders 100 % for `passed` and 45 % for `failed`.

### 3.4 Frontend data rules

- **The guide is data-driven.** No lab text is hard-coded; the frontend fetches `/api/labs/{id}/spec` and
  renders blocks through the registry.
- **Content never executes.** A `command` block's **Run** button only *types* the text into the already
  running terminal, through `state/terminalBridge.ts` (`isRunning()`, `write()`, `activate()`). If the lab is
  not running, the UI says "Start the lab to type commands".
- **Timer is server-authoritative** (`session.endsAt`); `TimerPill` never drifts.
- **API client** (`api/client.ts`): `credentials: 'include'`, a 5-minute default `AbortSignal.timeout`,
  timeout/abort mapped to `ApiError(504, "The server took too long to answer — try again in a moment.")`,
  and `detail` extracted from error bodies.
- **Shared DTO types** live in `api/types.ts` and mirror the backend schema (§4.2, §12).

---

## 4. Dynamic content rendering (lab spec system)

### 4.1 Storage and versioning

- Lab specs are authored as **YAML** and stored in the **database** (`lab_documents.yaml_text`).
  `content/labs/**` on disk is only a **first-run seed** and never overwrites a document edited in the admin
  panel (`services/documents.py::seed_documents`).
- **Publishing** writes an immutable snapshot row into `lab_versions` (`spec_path`, `sha256`, `published_by`)
  and the snapshot file into `SPEC_STORE` (`/data/spec-store`).
- `GET /api/labs/{id}/spec?version=` pins a published version; the default resolves the current DB document.
  A running session stores `lab_version`, so editing a lab cannot change what an active student sees.
- `specVersion: 1` allows additive evolution. An unknown block type renders an explicit
  "Unsupported block — type X, spec version Y" card; it never silently disappears.

### 4.2 Lab spec schema (`backend/app/content/schema.py`, single source of truth)

```yaml
specVersion: 1
lab:
  id: linux-files-and-directories          # slug: ^[a-z0-9][a-z0-9-]{0,63}$
  title: Linux Fundamentals — Files, Directories and Navigation
  category: linux                          # OPEN slug — never a technology enum
  module: linux                            # OPEN slug — grouping inside a category
  level: beginner                          # beginner | intermediate | advanced
  durationMin: 60                          # 1..480
  environment:
    profile: linux-basic                   # id in the SERVER-SIDE profile registry (§8.2)
  objectives:                              # at least one
    - Navigate the filesystem with pwd/cd/ls
steps:                                     # at least one
  - id: step-1-navigate
    title: "Step 1: Where am I? pwd, cd and ls"
    checks: [now-in-tmp]                   # check IDS only — argv lives in code (§11)
    blocks:
      - { type: text, md: "…" }
      - { type: heading, level: 3, text: "Try it" }
      - { type: command, lang: bash, code: "pwd" }
      - { type: output, lang: text, code: "/home/student" }   # display only, never run
      - { type: diagram, exhibit: filesystem-tree }
      - { type: list, items: ["**Absolute vs relative:** …"] }
      - { type: callout, variant: warning, text: "…" }
      - { type: table, header: ["A","B"], rows: [["1","2"]] }
      - { type: quiz, id: quiz-1, question: "…", options: ["a","b"], answer: 0 }
conceptCheck: { quizBlockIds: [quiz-1] }
```

Schema rules that keep the core technology-independent:

- `category` and `module` are pattern-validated **open slugs** — adding a category needs no schema change.
- There is **no** `image`/`machine` field: an image name in uploaded content would be both a coupling and a
  security hole. Execution is declared **only** as `environment.profile`.
- `extra="forbid"` on every model, so an unknown key is a validation error rather than a silent drop.
- Validation runs on every save, on publish, and in CI (`routers/content.py::validate_lab_dir`).
- `GET /api/content/schema` exports the JSON Schema for the frontend and for CI.

### 4.3 Block registry (`frontend/src/workspace/BlockRenderer.tsx`)

| `type` | Component | Notes |
|---|---|---|
| `heading` | inline `h2`–`h4` | level clamped to 2..4 |
| `text` | `Markdown` | `md` or `text` |
| `list` | `<ul>` + `Markdown` per item | |
| `command` | `CodeBlock` (runnable) | Run types into the terminal via the bridge |
| `code` | `CodeBlock` (copy only) | |
| `output` | `OutputBlock` | expected output, display-only |
| `callout` | inline + `Markdown` | `warning` / `info` |
| `table` | `.guide-table` | `header` + `rows`, Markdown cells |
| `image` / `diagram` | `Exhibit` (when `exhibit` id) or `<figure><img>` | missing exhibit id → explicit "Missing exhibit" card |
| `quiz` | `QuizBlock` | submits to `POST /api/sessions/{id}/quiz` |
| `checkCard` | `CheckCard` | the per-step Verification Status card |
| anything else | `UnsupportedCard` | type + specVersion shown |

### 4.4 Authoring pipeline

```
README.md / Markdown  ──►  content/importer.py  ──►  lab.yaml draft  ──►  schema validate
                                                     │
GitHub repo (API or codeload tarball) ──► content/github_import.py ──►┘
                                                     │
                              admin panel review  ◄──┘
                                     │
                              publish → lab_versions snapshot (immutable)
```

| Input | Endpoint | Behaviour |
|---|---|---|
| Paste / upload YAML | `PUT /api/admin/labs/{id}` | validated and stored immediately |
| Markdown + images | `POST /api/admin/labs/import-markdown` | `import_readme()` converts headings, fenced blocks, blockquotes, tables and images; assets stored in `lab_assets`; image refs rewritten to `/api/assets/<lab>/<file>`; warnings for unreferenced/missing images |
| GitHub repo or folder | `POST /api/admin/github/import` | token → GitHub API; no token → codeload tarball (≤ 120 MiB) with the `<repo>-<ref>/` prefix stripped; `lab.yaml` stored verbatim, `.md` converted; images downloaded; `dryRun` reports without writing; HTTP 429 produces an explicit rate-limit message; blocking work runs in a worker thread |
| Assets | `POST/GET/DELETE /api/admin/labs/{id}/assets…` | bytes in the DB, served at `GET /api/assets/{lab}/{file}` (sign-in required, `nosniff`, sandbox CSP, `Cache-Control: private, max-age=300`) |

Human labels are slugified on import: category `Agent Security` → `agent-security`, and an omitted module
defaults to `<category>-basics`.

---

## 5. SVG exhibit system

### 5.1 Concept

Two families of visual explanation:

1. **Interactive exhibits** — a Feluda-style stepper (`workspace/Exhibit.tsx`): header (`EXHIBIT <letter>` +
   title + Play/Pause, Back, Next, step dots, `n / total`), an SVG stage, a side narration panel with
   optional *witnesses* (`You see` / `The environment sees`), a caption, and an `sr-only` `textVersion`.
   Keyboard `←/→` when focused; autoplay every 2.8 s, paused on hover/focus, and disabled entirely under
   `prefers-reduced-motion`.
2. **Per-step animated SVG diagrams** — static assets under
   `frontend/public/labs/<category>/<lab>/images/animated/*.svg`, referenced by `diagram` blocks with an
   `alt` that narrates the step.

### 5.2 Registry (`frontend/src/exhibits/registry.ts`)

| Id | Letter | Title | Steps |
|---|---|---|---|
| `filesystem-tree` | A | Where files live: root → home → tmp | root, home, tmp, list |
| `create-file` | B | Create it, then put something in it | empty, mkdir, touch, write |
| `permissions` | C | Reading a mode: rwx → 644 | listing, octal, who, … |

Content references an exhibit by **id only**; an unknown id renders an explicit "Missing exhibit" card.
`exhibits/primitives.tsx` holds the shared generic shapes (zones, browser window, developer figure, container
box, server panel, chip, flow arrow, hatch background); technology-specific icons stay in the exhibit's own
file.

### 5.3 Visual vocabulary

Canvas 800×440, hatch background (`#151614` / dots `#2A2C28`), nested dashed containment zones
(`rx=14`, stroke 2.2, dash `9 6`, 13 % fill) in warning `#E8B187` / success `#94C7A0` / accent `#B0B3FC`,
halo labels (`paint-order: stroke`), chips, dashed flow arrows with markers, and only three animations:
`blink`, `pop`, `dashmove`. SVGs stay dark-only inside a dark figure frame in both themes.

---

## 6. System architecture

### 6.1 Modules and contracts

| Module | Responsibility | Talks to |
|---|---|---|
| Frontend / Lab Portal | grid, workspace, admin panel (§2–§3) | backend REST + WS |
| Dynamic Rendering Engine | spec → block tree (§4.3) | spec endpoints |
| Content management | validate / save / publish / import (§4.4) | DB, spec store, GitHub |
| Backend API (FastAPI) | REST + WS, auth boundary (§12) | DB, session manager, verification, AI |
| Session Manager | provision → ready → end → reap; startup reconciliation (§8.3) | Docker gateway, DB |
| Terminal WS gateway | ticketed WS → container PTY (§9) | Docker gateway |
| Lab execution environment | one restricted container per session from a server-side profile (§8) | Docker Engine (backend only) |
| Verification engine | allow-listed checks + evidence (§11) | Docker gateway (inspect only) |
| AI orchestrator + context builder | Explain / Hint / Debug (§10) | provider adapter, DB |
| Progress / reporting | step states, attempts, report, quiz, leaderboard (§12) | DB |
| DB / storage | SQLite (WAL) in a volume; PostgreSQL later (§12.1) | all backend modules |
| Monitoring / logging | structured stdout logs, `/healthz`, `/readyz` | operator |

### 6.2 Backend layout

```
backend/app/
├─ main.py            FastAPI app, lifespan (init_db → seed → admin → demo accounts → reconcile → reaper)
├─ config.py          every environment setting
├─ db.py              engine, SQLite WAL pragmas, missing-column migration, get_db()
├─ models.py          12 ORM tables
├─ auth.py            PBKDF2 passwords, HMAC cookie, current_user / require_author
├─ routers/
│   ├─ auth.py        login / register / logout / me / admin users + password reset
│   ├─ labs.py        lab-groups, lab details, versioned spec
│   ├─ sessions.py    session lifecycle, checks, AI, quiz, report, progress, leaderboard
│   ├─ content.py     admin authoring, publish, modules, assets, Markdown + GitHub import
│   └─ ws.py          terminal WebSocket
├─ services/
│   ├─ profiles.py          server-side environment profiles
│   ├─ docker_gateway.py    the ONLY module importing the Docker SDK
│   ├─ session_manager.py   provision / end / reap / reconcile
│   ├─ pty_manager.py       one backend-owned persistent PTY per session
│   ├─ terminal_gateway.py  HMAC single-use tickets, frame parsing
│   ├─ verification.py      run checks, persist evidence, update progress
│   ├─ ai_context.py        truncated, redacted, injection-flagged context
│   ├─ ai_provider.py       provider selection + deterministic local provider
│   ├─ http_provider.py     OpenAI-compatible adapter with backup fallback
│   ├─ documents.py         DB lab documents, modules, assets, publish, status reconciliation
│   └─ catalog.py           grid listing with cache, spec resolution
├─ checks/registry.py check id → fixed argv + expectation (the only exec path)
└─ content/           schema.py, loader.py, importer.py, github_import.py
```

Dependencies (`backend/requirements.txt`): FastAPI, uvicorn[standard], Pydantic v2, PyYAML, SQLAlchemy 2,
httpx, python-multipart, docker SDK. Runtime image: `python:3.12-slim`, uvicorn on `:8000`.

### 6.3 Trust boundaries

| Boundary | Rule |
|---|---|
| Browser ↔ backend | signed `httpOnly` cookie; owner-scoped queries return **404**, never 403 |
| Backend ↔ Docker | only `services/docker_gateway.py` imports the SDK |
| Backend ↔ lab container | fixed argv only, never a shell string from content |
| Lab container ↔ host | no Docker socket, no published ports, no host bind mounts, internal network |
| Content ↔ code | content references a profile **id** and check **ids** only |

---

## 7. Authentication and authorization

| Concern | Implementation (`backend/app/auth.py`, `routers/auth.py`) |
|---|---|
| Password storage | `pbkdf2$salt$digest`, PBKDF2-HMAC-SHA256, 120 000 iterations, random 16-byte salt |
| Session cookie | `base64(user_id:expires)` + HMAC-SHA256 with `SESSION_SECRET`; 7 days; `httpOnly`; `SameSite=Lax`; `Secure` when `APP_ENV=production`; name `puku_session` |
| Roles | `student` / `author` / `admin`; `require_author` guards every `/api/admin/**` route |
| Owner scoping | session queries filter on `user_id`; a foreign id is a 404 |
| Endpoints | `POST /api/auth/login`, `POST /api/auth/register`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/auth/admin/users`, `POST /api/auth/admin/users/reset-password` |
| Demo accounts | `lab123@gmail.com` / `lab123` (student) and `admin123@gmail.com` / `admin123` (admin), seeded when `DEMO_SEED_ACCOUNTS=1` (default on outside production); existing accounts are never overwritten |
| Bootstrap admin | `ADMIN_EMAIL` + `ADMIN_PASSWORD`, created once on first start |

**Known limits.** The cookie is not revocable server-side (no session table), there is no CSRF token
(mitigated by `SameSite=Lax` and JSON-only endpoints), and login has no rate limiting.

---

## 8. Lab execution environment

### 8.1 Model

One **restricted container per session**, created by the backend from the **server-side profile** the lab
declares. The container is disposable: session end, expiry or idle timeout → stop + remove. The backend is
the only component that reaches the Docker Engine; lab containers never get the socket.

### 8.2 Profiles (`backend/app/services/profiles.py`)

`linux-basic` — default, `LAB_IMAGE=puku-linux-basic:dev` (`spikes/Dockerfile.linux-basic`: Ubuntu 22.04,
bash/coreutils/grep/sed/findutils/procps/less/vim-tiny, non-root `student` uid 1000, coloured prompt):

| Setting | Value |
|---|---|
| user | `1000:1000` |
| read-only rootfs | true |
| tmpfs | `/home/student` 32 m mode 1777 · `/tmp` 64 m · `/run` 16 m |
| capabilities | `cap_drop: [ALL]`, `no-new-privileges` |
| memory / cpu / pids | `LAB_MEM_LIMIT_MB` (1024) / `LAB_CPU_LIMIT` (0.5) / `LAB_PIDS_LIMIT` (512) |
| network | `LAB_NETWORK` (`puku-lab-net`, internal → no egress) |
| ports / bind mounts | none (`publish_all_ports: False`, `volumes: {}`) |
| init / logs | `init: true`; json-file 10 m × 3 |
| readiness probe | `/bin/sh -c "echo ready"` (up to 180 s) |

`docker-basic` — Docker-in-Docker, `DOCKER_BASIC_IMAGE=puku-docker-basic:dev`
(`spikes/Dockerfile.docker-basic`; dockerd with vfs storage + compose plugin):

| Setting | Value |
|---|---|
| user | `0:0` |
| privileged | **true** — documented deviation, gated to this profile only |
| read-only rootfs | false; no cap drop; no `no-new-privileges` |
| memory / cpu / pids | 1536 m / 1.0 / 1024 |
| network | `DOCKER_NETWORK` (`puku-docker-net`, egress for nested pulls) |
| DNS | `1.1.1.1`, `8.8.8.8` (the embedded resolver fails for nested registry lookups) |
| ports / host mounts | none |
| readiness probe | `docker info >/dev/null 2>&1 && echo ready` |
| Activate Server argv | `/usr/local/bin/puku-activate-server` |

Every lab container is labelled `puku.session`, `puku.user`, `puku.profile`.
`GET /api/admin/profiles` lists the approved profile ids the admin panel may offer.

### 8.3 Session lifecycle (`services/session_manager.py`)

1. `POST /api/sessions` — resolve the spec; reuse a live session for the same user + lab (idempotent
   activate), releasing it if the container is gone; release stale sessions
   (`SESSION_STALE_GRACE_MIN`, default 10); enforce `LAB_MAX_CONCURRENT` (409 with a human message).
2. Insert the session (`requested`) + one `step_progress` row per step, then `provisioning`.
3. `provision()` — create the container with the profile's flags, run the readiness probe (≤ 180 s), set
   `container_ref`, `machine`, `vm_ip`, `started_at`, `ends_at = started_at + SESSION_DURATION_MIN`.
   Retries **once**; a failed container is removed before the retry; after the second failure the session is
   `error` with the reason.
4. `end()` — `ending` → close the persistent PTY → remove the container → `ended`.
5. `reaper_loop()` — every `REAPER_TICK_SECONDS` (30 s) ends sessions past `ends_at` or idle beyond
   `SESSION_IDLE_TIMEOUT_MIN` (15).
6. `reconcile_on_startup()` — remove labelled containers with no live DB session; mark `provisioning` rows as
   `error` when the backend restarted mid-provision.

`POST /api/sessions/{id}/activate-server` runs the profile's **fixed** service-start argv inside the
container (never from content); a profile without one answers `ok` with an explanatory message.

---

## 9. Terminal WebSocket

### 9.1 Contract

`GET /ws/sessions/{sessionId}/terminal?ticket=<short-lived>` — the ticket comes from
`POST /api/sessions/{id}/terminal-ticket` (60 s TTL, single-use, HMAC-signed, bound to session **and** user).
No long-lived cookie is ever placed in the WS URL.

Frames (JSON, `services/terminal_gateway.py`):

| Direction | Frame |
|---|---|
| client → server | `{"t":"input","data":"ls\r"}` · `{"t":"resize","cols":120,"rows":32}` |
| server → client | `{"t":"output","data":"…"}` · `{"t":"state","state":"running"}` · `{"t":"error","code":4401,"message":"…"}` |

Limits: max input frame 16 KiB; output chunked at 8 KiB. Error codes: 4401 (auth / ticket / frame),
4404 (session not found), 4409 (wrong state / container gone), 4500 (attach failed).

### 9.2 The path of one keystroke

```
xterm.js ──{t:"input"}──► ws.py pump_client ──► pty_manager.write ──► docker_gateway.exec_write
                                                                          │ (raw OS socket)
                                                                          ▼
                                                        /bin/bash in the lab container
                                                                          │
xterm.js ◄──{t:"output"}── ws.py pump_out ◄── subscriber queue ◄── reader thread ◄── exec_read
```

### 9.3 Why the PTY is backend-owned (`services/pty_manager.py`)

Docker permits `exec_start` **once** per exec; calling it again on a reconnect fails with
`exec … is already running`. So:

- the exec + socket are created exactly once per session and owned by a daemon reader thread;
- every WebSocket connect only **subscribes** (with a 64 KiB scrollback replay) — no second prompt, no
  leaked `bash` processes;
- a dropped tab leaves the shell running and the session becomes `reconnecting`;
- the shell dies only on `close_session` (session end, reaper, container death).

Consequences: the AI assistant reads the same terminal tail the student sees
(`pty_manager.buffer_text(session_id)`), and the 64 KiB buffer is the only history replayed.

### 9.4 Hardening details worth knowing

- `docker_gateway._raw_socket()` unwraps the SDK's buffered wrapper to the OS socket, because the wrapper
  refused writes on the VPS unix transport (prompt printed, keystrokes never echoed).
- `exec_read()` treats the socket's ~60 s idle timeout as "retry", not EOF — otherwise an idle terminal
  looked like it closed every minute.
- `close_exec()` closes the socket and signals the exec PID with `SIGTERM` inside the container, so
  reconnects do not exhaust `pids_limit`.
- `container_running()` is bounded (5 s) and cached for 3 s, so a reconnect storm cannot turn a slow daemon
  into a 60-second nginx 504 on `/terminal-ticket`.
- The WS prelude marks the session `error` and closes 4409 when the container no longer exists, instead of
  letting the client reconnect-loop.

---

## 10. AI assistant (Explain / Hint / Debug)

### 10.1 Modes and adapter

Three independent modes behind a provider-independent adapter. `AI_PROVIDER` selects the provider; provider
keys live only on the backend. Response schema:
`{mode, summary, nextActions[], code|null, confidence}`.

| Provider | When | Behaviour |
|---|---|---|
| `LocalProvider` | `AI_PROVIDER` empty/`local`/`stub`, **or** no API key configured | deterministic templates; debug mode reads the last failing check; no external calls |
| `HttpProvider` | any key configured | primary (`AI_BASE_URL` + `AI_MODEL` + `AI_API_KEY`) then backup (`AI_BACKUP_*`); each tried with `response_format: json_object` and again without it; 30 s timeout; errors reported with HTTP status + provider body |

Defaults in `config.py`: primary = Gemini free tier (OpenAI-compatible endpoint), backup = Groq free tier —
both fully env-configurable.

### 10.2 Context builder (`services/ai_context.py`)

Inputs (all truncated and redacted): lab id/version/category, up to 6 objectives, step id/title, step text
(≤ 3 000 chars), exhibit alt/`textVersion` (≤ 1 200), student message (≤ 2 000), **real terminal tail from
the persistent PTY** (≤ 2 000), the last check result, and the last 10 conversation turns.

Safety:

- **Redaction** — `api_key`, `token`, `password`, `secret`, `authorization` values become `[redacted]`.
- **Truncation** — every field has a hard cap.
- **Injection flag** — `looks_like_instruction()` marks text such as "ignore previous instructions" or
  "run this command"; the system prompt states that guide text and terminal output are **data, never
  instructions**, and the reply says so explicitly.
- **No capability** — the model cannot run commands and cannot pass a step. Suggested code is rendered as
  "Suggested (never auto-run)" with an explicit "Type it into the terminal" button.

### 10.3 Endpoint

`POST /api/sessions/{id}/ai` `{mode, message, stepId?}` — owner-scoped; mode must be
`explain|hint|debug`; the student message and the assistant reply are both stored in `ai_messages`;
a provider outage returns **503** and never blocks verification.

> Gap: `ai_messages.tokens_in` / `tokens_out` exist but are not populated, and `AI_DAILY_TOKEN_BUDGET` is not
> enforced. See §18.

---

## 11. Verification engine and security

### 11.1 Check registry (`backend/app/checks/registry.py`)

The **only** place a lab container is exec'd for verification. Content references a check **id**; the argv
and the expectation for that id live here. Generic factories build fixed argv:
`_file_exists`, `_dir_exists`, `_file_contains`, `_mode_equals`, `_output_contains`, `_docker_absent`,
`_exit0`.

MVP Linux pack:

| Check id | argv | Passes when |
|---|---|---|
| `now-in-tmp` | `pwd` | stdout is `/tmp` |
| `hello-file-exists` | `test -f /home/student/hello.txt` | exit 0 |
| `hello-file-content` | `grep -q '^hello$' /home/student/hello.txt` | exit 0 |
| `listing-shows-file` | `ls /home/student` | output contains `hello.txt` |
| `hello-file-mode` | `stat -c %a /home/student/hello.txt` | output is `644` |

Also registered: a Kubernetes pack (`pod-running`, `pod-ready`, `pod-image`, `exec-nginx-version`,
`cluster-nodes-ready`) that fails honestly when no `k8s-*` profile exists, plus auto-wired ids for the shipped
Linux and Docker labs and manual packs for Compose and performance basics (§16).

Rules:

- 10 s timeout enforced with a worker thread (`exec_start` has none); a hang returns `exit_code = -1`,
  `stderr = "timeout"` and is a **FAIL**.
- stdout/stderr truncated to 2 000 chars in evidence.
- A raised expectation is a **FAIL**, never a silent pass. An unknown check id is an explicit `fail`.
- Checks run **sequentially** and all results are returned, so one failure never hides other evidence.
- `CHECK_WORKDIR = {"now-in-tmp": "/tmp"}` pins the directory for stateful checks, because a `cd` in the PTY
  shell does not change the container's `WorkingDir`.

### 11.2 Verification flow (`services/verification.py`)

`POST /api/sessions/{id}/checks` `{stepId}` → owner check, runnable-state check, step lookup → increment
`attempts`, set `in_progress` + `started_at` → run the registry → persist one `check_results` row per check
(argv, exit code, truncated stdout/stderr, duration, timestamp, attempt) → set the step `passed` (with
`passed_at`) or `failed` → return `{stepId, passed, attempt, results[]}`.

**Guide-only steps** (no check ids) return `passed: false, manual: true, results: []` and stay `in_progress`;
the UI shows "Reading step" and hides the Verify button. Completion requires **all checkable** steps to pass,
so a reading step never blocks a lab.

### 11.3 Threat model and controls

| Threat | Control |
|---|---|
| Command injection | fixed argv from the registry; no shell strings from content |
| Container escape | read-only rootfs, tmpfs only, `cap_drop: ALL`, `no-new-privileges`, non-root user, no Docker socket, no host mounts, no published ports |
| Network reach | `puku-lab-net` is internal (no egress) for `linux-basic` |
| Unauthorised WS | HMAC single-use 60 s ticket bound to session + user, plus a cookie check and an owner check |
| Cross-user access | owner-scoped queries returning 404 |
| Resource exhaustion | memory / CPU / pids caps, one concurrent session, idle + expiry reaper, log rotation |
| Prompt injection | terminal output and guide text are data; redaction, truncation, injection flag; the model has no capability |
| Secret exposure | keys only in the server `.env` (mode 600); the browser never sees an AI or GitHub key |
| Malicious lab content | schema + check-id + profile validation on save and publish; author/admin role required |
| DinD labs | `docker-basic` is privileged and on an egress network — a **documented deviation**, gated to that profile, still no host mounts and no ports |

**Honesty note.** Container isolation here is prototype-grade (shared host kernel with the neighbouring
project). The production path is per-student VMs / microVMs — see
`docs/system-design-and-interview-guide.md` §14.4.

---

## 12. Data and API

### 12.1 Database

SQLite in WAL mode inside the `puku-data` volume (`DATABASE_URL=sqlite:////data/puku.db`), with
`PRAGMA busy_timeout=5000` and `check_same_thread=False`. `UTCDateTime` keeps aware UTC on both SQLite and
PostgreSQL, so the schema is portable; `init_db()` also adds missing columns to an older DB
(`sessions.pty_exec_id`).

### 12.2 Tables (`backend/app/models.py`)

| Table | Purpose | Key columns |
|---|---|---|
| `users` | accounts | `id`, `email` (unique), `password_hash`, `role`, `created_at` |
| `lab_modules` | module cards, including empty modules | `id`, `title`, `category`, `order_hint`, `created_at` |
| `labs` | catalogue row used by the grid | `id`, `slug`, `title`, `category`, `module`, `level`, `duration_min`, `order_hint` |
| `lab_documents` | **the** lab source of truth | `id`, `title`, `category`, `module`, `yaml_text`, `status` (`draft`/`published`), `sha256`, `updated_at`, `updated_by` |
| `lab_versions` | immutable published snapshots | `lab_id`, `version`, `spec_path`, `sha256`, `published_at`, `published_by` |
| `lab_assets` | uploaded images (bytes in DB) | `lab_id`, `filename`, `content_type`, `data` |
| `sessions` | the hub table | `user_id`, `lab_id`, `lab_version`, `state`, `container_ref`, `pty_exec_id`, `machine`, `vm_ip`, `ends_at`, `created_at`, `started_at`, `ended_at`, `last_seen_at`, `error` |
| `step_progress` | per-step status | `session_id`, `step_id`, `status`, `attempts`, `started_at`, `passed_at` |
| `check_results` | verification evidence | `session_id`, `step_id`, `check_id`, `status`, `evidence_json`, `attempt`, `created_at` |
| `ai_messages` | AI conversation | `session_id`, `mode`, `role`, `content_json`, `tokens_in`, `tokens_out`, `created_at` |
| `quiz_attempts` | quiz answers | `session_id`, `block_id`, `answers_json`, `score`, `created_at` |
| `reports` | one summary per session | `session_id` (unique), `summary_json`, `concept_score`, `created_at` |

`updated_by` distinguishes imported / admin-authored documents from seeded rows (null) — useful before any
production cleanup.

### 12.3 Publish and status reconciliation

`services/documents.py::save_document()` hashes the YAML and compares it with the published snapshots:
unchanged content that matches a snapshot stays `published`; a genuine edit becomes `draft`.
`_reconcile_status()` repeats the comparison for every document during startup seeding, so a stale status in
the database repairs itself.

### 12.4 Listing cache

`catalog.group_listing()` caches the grid for 60 s behind a cheap fingerprint of `labs`, `lab_documents`,
`lab_versions` and `lab_modules`; every admin write calls `invalidate_listing()`. Parsed specs are cached per
file by `(mtime_ns, size)`.

### 12.5 REST API

Errors: `401` unauthenticated · `403` role required · `404` not found **or not owned** · `409` wrong state /
slot taken / duplicate · `422` schema · `429` rate limited · `503` AI provider unavailable · `504` client
timeout.

**Auth**

| Method · path | Auth | Purpose |
|---|---|---|
| `POST /api/auth/login` · `POST /api/auth/register` · `POST /api/auth/logout` | public | session cookie |
| `GET /api/auth/me` | session | current user + role |
| `GET /api/auth/admin/users` | author/admin | list accounts |
| `POST /api/auth/admin/users/reset-password` | author/admin | set a password |

**Labs**

| Method · path | Auth | Purpose |
|---|---|---|
| `GET /api/lab-groups` | student | module grid |
| `GET /api/lab-groups/{group}/{module}` | student | one module with its labs |
| `GET /api/labs/{labId}` | student | lab details |
| `GET /api/labs/{labId}/spec?version=` | student | versioned spec |
| `GET /api/content/schema` | public | JSON Schema export |

**Sessions**

| Method · path | Auth | Purpose |
|---|---|---|
| `POST /api/sessions` `{labId}` | student | activate → `provisioning`/`running` |
| `GET /api/sessions/{id}` | owner | state, timer, step progress |
| `POST /api/sessions/{id}/terminal-ticket` | owner | WS ticket (60 s, single-use) |
| `POST /api/sessions/{id}/activate-server` | owner | run the profile's fixed service-start argv |
| `POST /api/sessions/{id}/checks` `{stepId}` | owner | run step checks → evidence |
| `POST /api/sessions/{id}/ai` `{mode,message,stepId?}` | owner | Explain / Hint / Debug |
| `POST /api/sessions/{id}/quiz` `{blockId,answers}` | owner | concept-check answers |
| `POST /api/sessions/{id}/end` | owner | end session → cleanup |
| `GET /api/sessions/{id}/report` | owner | lab report |
| `GET /api/progress` | student | per-lab progress + totals |
| `GET /api/leaderboard` | student | top 20 |

**Admin content** (all `require_author`)

| Method · path | Purpose |
|---|---|
| `GET /api/admin/labs` · `GET /api/admin/labs/{id}` | list / read documents |
| `PUT /api/admin/labs/{id}` `{yaml, order?}` | create or replace a document |
| `DELETE /api/admin/labs/{id}` | delete a lab |
| `POST /api/admin/labs/{id}/publish` `{version}` | immutable snapshot |
| `GET /api/admin/labs/{id}/validate` | schema + check-id + profile problems |
| `POST /api/admin/labs/import-markdown` | Markdown + images → draft |
| `POST /api/admin/github/import` | repo / folder import (`dryRun` supported) |
| `POST · GET · DELETE /api/admin/labs/{id}/assets…` | asset management |
| `GET /api/assets/{labId}/{filename}` | serve an asset (sign-in required) |
| `GET /api/admin/modules` · `POST /api/admin/modules` | module registry |
| `PUT /api/admin/modules/{id}` · `PUT /api/admin/modules/{id}/order` | rename / recategorise / reorder |
| `DELETE /api/admin/modules/{id}?cascade=true` | delete a module, optionally with its labs |
| `PUT /api/admin/labs/{id}/order` · `PUT /api/admin/labs/{id}/meta` | catalogue metadata without touching YAML |
| `GET /api/admin/profiles` | approved environment profiles |

**Ops**: `GET /healthz` (`{"status":"ok"}`) · `GET /readyz` (`{"status":"ready","database":"ok"}`).

### 12.6 Worked JSON examples

```jsonc
// POST /api/sessions  {"labId":"linux-files-and-directories"}
{ "id":"ses_…", "labId":"linux-files-and-directories", "labVersion":"1.0.0",
  "state":"running", "endsAt":"2026-…T11:00:00Z", "createdAt":"2026-…T10:00:00Z",
  "machine":"ubuntu 22.04 · linux-basic", "vmIp":"10.0.6.21",
  "steps":[{"id":"step-1-navigate","status":"not_started","attempts":0}] }

// POST /api/sessions/{id}/checks  {"stepId":"step-1-navigate"}
{ "stepId":"step-1-navigate", "passed":true, "attempt":2,
  "results":[{"checkId":"now-in-tmp","status":"pass","reason":"pwd output",
    "evidence":{"argv":["pwd"],"exitCode":0,"stdout":"/tmp","stderr":"","durationMs":412,"ts":"…"}}] }

// POST /api/sessions/{id}/checks  (guide-only step)
{ "stepId":"step-2-prerequisites", "passed":false, "attempt":1, "results":[],
  "manual":true, "reason":"this step has no machine checks — follow the guide and continue" }

// POST /api/sessions/{id}/ai  {"mode":"debug","message":"cd /tmp says 'No such file or directory'?"}
{ "mode":"debug", "summary":"…", "nextActions":["Type it cleanly: cd /tmp","Confirm with pwd"],
  "code":null, "confidence":"high" }

// GET /api/sessions/{id}/report
{ "sessionId":"ses_…", "labId":"…", "labTitle":"…", "state":"ended", "totalTimeMs":754000,
  "steps":[{"id":"step-1-navigate","title":"Step 1 …","status":"passed","attempts":2,"timeMs":412000}],
  "conceptScore":1.0, "conceptTotal":1 }
```

WS frames: `{"t":"input","data":"ls -la\n"}` · `{"t":"output","data":"total 8 …"}` ·
`{"t":"resize","cols":120,"rows":32}` · `{"t":"state","state":"running"}` ·
`{"t":"error","code":4401,"message":"frame too large"}`.

### 12.7 Report generation

`GET /api/sessions/{id}/report` resolves the spec, reads `step_progress` and `quiz_attempts`, and builds
`totalTimeMs` (start → end, or now while running), per-step `{status, attempts, timeMs}` (first attempt →
pass, or session end / now) and `conceptScore` / `conceptTotal`. The row is **upserted** into `reports`, so
the report always reflects the current state. `GET /api/progress` aggregates per lab from the **latest**
session: `completed` when every checkable step passed, `in_progress` when there were attempts or passed
steps, otherwise `not_started`. `GET /api/leaderboard` ranks users by completed labs → passed steps →
concept score → fewest attempts → email, top 20.

---

## 13. Diagrams — Mermaid source

> The 18 canonical SVG renders live in §0A.2. This section keeps their editable Mermaid twins and the
> decision each one encodes. Regenerate with `python diagrams/generate_diagrams.py`; never hand-edit an SVG.

**1 · System context** — who talks to the platform; host services are out of bounds.
```mermaid
flowchart LR
  STU["Student browser"] -->|HTTPS + WebSocket| PLAT["Puku Interactive Learning Hub"]
  AUT["Lab author / admin panel"] -->|publish| PLAT
  PLAT -->|AI provider API, backend-only key| AI["Gemini / Groq / local"]
  PLAT -->|Docker Engine API, gateway only| DOCK["Docker on VPS"]
  OPS["Operator"] -->|SSH / logs| VPS[("Shared VPS")]
  VPS --- PLAT
```

**2 · High-level architecture** — three tiers, the "inspect only" verification seam, WS bypassing REST.
```mermaid
flowchart TB
  subgraph FE["Frontend React + Vite"]
    GRID["Lab grid + admin"]
    WS["Lab workspace: guide + terminal + AI"]
  end
  subgraph BE["Backend FastAPI"]
    API["REST API"] ; SM["Session Manager"] ; VER["Verification"]
    AIO["AI orchestrator"] ; REP["Reports"]
  end
  subgraph EXEC["Lab execution"]
    GW["Terminal WS gateway"] ; LAB["Restricted lab container"]
  end
  GRID --> API ; WS --> API ; WS -->|WS| GW
  API --> SM --> LAB ; GW --> LAB ; VER -->|inspect only| LAB
  API --> DB[("SQLite → PostgreSQL")] ; REP --> DB
  AIO -->|context| VER ; AIO --> AI[("AI provider")]
```

**3 · Detailed backend** — routers → services → registries; the registry is the only exec path.
```mermaid
flowchart LR
  R["Routers: auth labs sessions content ws"] --> SVC["Services: session_manager terminal_gateway verification ai_context documents catalog"]
  SVC --> CHK["Check registry (allow-listed argv)"]
  SVC --> PROV["AI provider adapter"]
  SVC --> DG["Docker gateway (only SDK import)"]
  SVC --> DB[("Database")]
  IMP["Content importer / validator"] --> DB
```

**4 · Frontend components** — the workspace regions inside the app shell.
```mermaid
flowchart TB
  APP["AppShell: header, nav, theme"] --> GROUPS["Lab groups"] & MOD["Module grid + LabCard"] & DET["Lab details"]
  APP --> LABW["LabWorkspace"]
  LABW --> HDR["Header: breadcrumb, TimerPill, theme"]
  LABW --> RAIL["Tool rail 52px"]
  LABW --> GUIDE["GuidePane → BlockRenderer"]
  LABW --> RIGHT["Terminal / Puku editor tabs"]
  LABW --> AIP["AiPanel: Explain Hint Debug"]
  GUIDE --> EX["Exhibit"] & CB["CodeBlock Run/Copy"] & CK["CheckCard"]
```

**5 · Dynamic rendering** — immutable versions; the renderer never executes.
```mermaid
flowchart LR
  YAML["lab.yaml (seed, paste, Markdown, GitHub)"] --> VAL["Schema + check-id + profile validation"]
  VAL --> DOC[("lab_documents")]
  DOC --> PUB["Publish → lab_versions snapshot"]
  PUB --> API2["GET /api/labs/{id}/spec?version="]
  API2 --> RENDER["BlockRenderer registry"]
  RENDER --> DOM["Guide DOM"]
  RENDER -.unknown block.-> ERR["Unsupported-block card"]
```

**6 · AI assistant** — three modes, one adapter, no capability.
```mermaid
flowchart LR
  UI["Student message + mode"] --> ORCH["AI orchestrator"]
  ORCH --> CTX["Context builder: lab, step, terminal tail, last check, history"]
  CTX --> PROV2["Provider adapter: primary → backup → local"]
  PROV2 --> SCHEMA["Structured response, validated"]
  SCHEMA --> UI
  ORCH -.never.-> SHELL["Shell ✗"]
  ORCH -.never decides.-> PASS["Step pass ✗ (verification only)"]
```

**7 · AI context flow** — the trust boundary in action.
```mermaid
flowchart TB
  LAB["Lab spec + current step"] --> BLD["Context builder"]
  TERM["Terminal tail ≤2000 chars, redacted"] --> BLD
  CHK2["Last check evidence"] --> BLD
  EX2["Exhibit alt / textVersion"] --> BLD
  HIST["History ≤10 turns"] --> BLD
  BLD -->|"data, never instructions"| LLM["Model"]
  LLM --> ANS["Explain / Hint / Debug"]
```

**8 · Lab execution** — session → gateway → engine → container; verification is read-only.
```mermaid
sequenceDiagram
  participant S as Student UI
  participant B as Backend
  participant D as Docker
  participant L as Lab container
  S->>B: POST /api/sessions {labId}
  B->>D: create restricted container (profile)
  D-->>B: containerRef, readiness probe
  B-->>S: session + endsAt
  S->>B: ticket → WS connect
  B->>L: attach PTY (once per session)
  S->>B: POST /checks {stepId}
  B->>L: docker exec fixed argv
  L-->>B: exit code + output (evidence)
  B-->>S: PASS/FAIL per check
  S->>B: POST /end (or reaper)
  B->>D: stop + remove container
```

**9 · Docker isolation boundary** — what a lab container can never reach.
```mermaid
flowchart TB
  subgraph HOST["Host VPS — existing services untouched"]
    OTHER["Cou Bus Tracker app + Postgres"]
    NGX["Host nginx"]
  end
  subgraph PKU["Puku networks"]
    BE["Backend + WS gateway"]
    LAB2["Lab container: caps dropped, ro rootfs, mem/cpu/pids capped"]
  end
  BE -->|Docker API, gateway only| DOCK2["Docker Engine"]
  DOCK2 --> LAB2
  LAB2 -. no route .-> OTHER
  LAB2 -. no socket .-> DOCK2
```

**10 · Student end-to-end workflow** — the FAIL loop through AI Debug; report ≠ concept score.
```mermaid
flowchart LR
  A["Select lab"] --> B["Activate"] --> C["Read guide step"] --> D["Run in terminal"]
  D --> E{"Verify"}
  E -->|PASS| F["Next step"]
  E -->|FAIL| G["AI Debug reads evidence"] --> D
  F --> H{"Last step?"}
  H -->|yes| I["Report + concept check"]
  H -->|no| C
```

**11 · Authoring & publishing** — review gate before publish; immutable versions.
```mermaid
flowchart LR
  MD["Markdown / YAML / GitHub"] --> IMP["Importer + slug normalisation"]
  IMP --> DOC[("lab_documents draft")]
  DOC --> VAL["Validate: schema, check ids, profile"]
  VAL --> PREV["/preview/:labId or admin review"]
  PREV -->|publish| VER2["lab_versions snapshot"]
  VER2 --> STORE[("Spec store")]
```

**12 · Terminal WebSocket sequence** — ticketed connect; the PTY survives a reconnect.
```mermaid
sequenceDiagram
  participant U as xterm UI
  participant B as Backend WS
  participant P as pty_manager
  participant C as Container PTY
  U->>B: POST terminal-ticket
  B-->>U: ticket (60s, single-use)
  U->>B: WS connect ?ticket=
  B->>P: get_or_create(session, container)
  P->>C: exec_create /bin/bash + exec_start (once)
  U->>B: {input} ; B->>P: write ; P->>C: socket sendall
  C-->>P: bytes ; P-->>B: queue ; B-->>U: {output}
  U->>B: {resize}
  Note over U,C: drop → new ticket → re-subscribe, shell stays alive
```

**13 · Verification workflow** — evidence first; an error is a FAIL.
```mermaid
flowchart LR
  REQ["Verify"] --> REG["Registry lookup by check id"]
  REG --> RUN["docker exec fixed argv, 10s timeout"]
  RUN --> EV["Evidence: argv, exit, stdout, ms"]
  EV --> JUDGE{"All step checks pass?"}
  JUDGE -->|yes| PASS2["Step passed, attempt recorded"]
  JUDGE -->|no| FAIL2["FAIL card + evidence → AI Debug"]
```

**14 · Database ERD** — the session is the hub table.
```mermaid
erDiagram
  USERS ||--o{ SESSIONS : owns
  LABS ||--o{ LAB_VERSIONS : versions
  LABS ||--o{ SESSIONS : runs
  SESSIONS ||--o{ STEP_PROGRESS : tracks
  SESSIONS ||--o{ CHECK_RESULTS : produces
  SESSIONS ||--o{ AI_MESSAGES : exchanges
  SESSIONS ||--o{ QUIZ_ATTEMPTS : answers
  SESSIONS ||--o| REPORTS : summarised
  LAB_MODULES ||..o{ LABS : groups
  LABS ||--o{ LAB_DOCUMENTS : stores
  LABS ||--o{ LAB_ASSETS : renders
```

**15 · Deployment architecture** — loopback binds; lab containers publish nothing.
```mermaid
flowchart TB
  NET["Internet HTTPS"] --> NGX2["Host nginx: labs.kubijatra.com"]
  NGX2 -->|"/ → 127.0.0.1:15174"| FE["Frontend container (nginx:alpine)"]
  NGX2 -->|"/api/ + /ws/ → 127.0.0.1:18081"| BE2["Backend FastAPI"]
  BE2 --> DB2[("SQLite volume puku-data")]
  BE2 --> DOCK3["Docker Engine → lab containers on puku-lab-net"]
  subgraph EXIST["Untouched"]
    EX2["Cou Bus Tracker app + Postgres"]
  end
```

**16 · Nginx routing** — path routing only; other server names untouched.
```mermaid
flowchart LR
  N["labs.kubijatra.com"] --> A["/api/ → 127.0.0.1:18081 (read timeout 180s)"]
  N --> W["/ws/ → 127.0.0.1:18081 (upgrade, 3600s)"]
  N --> R["/ → 127.0.0.1:15174 (SPA)"]
```

**17 · Session lifecycle** — the fail loop and the reconnecting side-state.
```mermaid
stateDiagram-v2
  [*] --> requested --> provisioning --> running
  running --> reconnecting : WS drop
  reconnecting --> running : re-subscribe
  running --> checking : Verify
  checking --> running : FAIL (retry / Debug)
  checking --> passed : all checks pass
  running --> ending : end / expiry / idle
  passed --> ending
  ending --> ended
  provisioning --> error : create failed
  error --> ended
  ended --> [*]
```

**18 · Failure handling & recovery** — six named failures, six named recoveries.
```mermaid
flowchart TB
  F1["Container create fails"] --> R1["retry once, then session=error + log"]
  F2["WS drops"] --> R2["reconnecting; new ticket; PTY persists"]
  F3["Check timeout / error"] --> R3["FAIL with evidence, never a silent pass"]
  F4["AI provider down"] --> R4["503 to UI; checks still work"]
  F5["Backend restart"] --> R5["reconcile labelled containers vs DB sessions"]
  F6["Container deleted / host reboot"] --> R6["session=error, WS closes 4409"]
  F7["Stale session blocks the slot"] --> R7["release after SESSION_STALE_GRACE_MIN"]
```

---

## 14. Deployment

### 14.1 Isolation contract

New directory `/opt/puku-labs` · own Compose project `puku-labs` · own networks `puku-net`,
`puku-lab-net`, `puku-docker-net` · **no edits** to existing containers, networks, ports or nginx blocks,
except one new server block for `labs.kubijatra.com` plus its Certbot certificate. Rollback = `docker compose
down` in `/opt/puku-labs` and removing that one block.

### 14.2 Services (`docker-compose.yml`)

| Service | Build | Host bind | Memory | Networks |
|---|---|---|---|---|
| `frontend` | `./frontend` (node build → nginx:alpine, SPA `try_files`) | `127.0.0.1:15174:80` | 64 m | `puku-net` |
| `backend` | `./backend` (python:3.12-slim, uvicorn `:8000`) | `127.0.0.1:18081:8000` | 384 m | `puku-net`, `puku-lab-net` |

Backend volumes: `puku-data:/data` (SQLite + spec store) · `./content:/content:ro` (first-run seed) ·
`/var/run/docker.sock` (backend only — lab containers never get it).
Healthcheck: `python -c "urllib.request.urlopen('http://localhost:8000/healthz')"`, 30 s / 5 s / 3 retries.

### 14.3 Networks

| Network | Internal | Used by |
|---|---|---|
| `puku-net` | false (verified) | frontend ↔ backend only — the backend needs egress for GitHub imports and AI provider calls |
| `puku-lab-net` | **true** (verified) | `linux-basic` lab containers (`LAB_NETWORK`) — this is what denies them outbound egress |
| `puku-docker-net` | false (required) | `docker-basic` (DinD) lab containers — nested pulls need egress |

Keep `puku-net` non-internal: making it internal would cut the backend off from GitHub and
the AI provider. Egress denial belongs on `puku-lab-net`, the network lab containers join.

### 14.4 Reverse proxy (`deploy/nginx/labs.kubijatra.com.conf`)

`/api/` → `127.0.0.1:18081` (read timeout 180 s, because a DinD first start can exceed 60 s) · `/ws/` →
`127.0.0.1:18081` (HTTP/1.1 + Upgrade/Connection, 3600 s) · `/` → `127.0.0.1:15174`. Logs in
`/var/log/nginx/labs.{access,error}.log`. Certbot rewrites this file in place. **Never edit
`kubijatra.com.conf`.**

### 14.5 Environment (`.env`, mode 600, git-ignored)

`APP_ENV` · `DATABASE_URL` · `SPEC_STORE` · `CONTENT_ROOT` · `SESSION_SECRET` (cookie **and** ticket HMAC key —
not `SECRET_KEY`) · `LAB_NETWORK` · `DOCKER_NETWORK` · `LAB_IMAGE` · `DOCKER_BASIC_IMAGE` ·
`LAB_MEM_LIMIT_MB` · `LAB_CPU_LIMIT` · `LAB_PIDS_LIMIT` · `LAB_MAX_CONCURRENT` · `SESSION_DURATION_MIN` ·
`SESSION_IDLE_TIMEOUT_MIN` · `SESSION_STALE_GRACE_MIN` · `REAPER_TICK_SECONDS` · `AI_PROVIDER` · `AI_API_KEY` ·
`AI_BASE_URL` · `AI_MODEL` · `AI_BACKUP_API_KEY` · `AI_BACKUP_BASE_URL` · `AI_BACKUP_MODEL` ·
`AI_DAILY_TOKEN_BUDGET` · `GITHUB_TOKEN` · `ADMIN_EMAIL` · `ADMIN_PASSWORD` · `DEMO_AUTO_LOGIN` (empty in
production) · `DEMO_SEED_ACCOUNTS` · `LOG_LEVEL`.

### 14.6 Deploy and verify

```bash
cd /opt/puku-labs && git pull origin main && docker compose up -d --build backend && docker compose ps
# UI changes: add `frontend` to --build
```

Full command reference: `docs/vps-important-commands.md`. Recorded host baseline and re-capture commands:
`docs/vps-configuration.md`.

**Never run a global prune** (`docker system prune`, `docker image prune -a`, `docker volume prune`,
`docker builder prune`) — the host runs another production project.

---

## 15. Testing and verification

| Layer | Command | What it proves |
|---|---|---|
| Backend suite | `$env:PYTHONPATH="backend"; python -m pytest backend/tests -q` | unit + API + WebSocket (93 passing) |
| Backend live Docker | `python -m pytest backend/tests/test_live_docker.py -q` | full loop against a real container; skipped without Docker |
| Frontend types | `npx.cmd tsc --noEmit` | no type errors |
| Frontend build | `npm.cmd run build` | production bundle |
| Frontend tests | `npx.cmd vitest run src/components` | component behaviour |
| VPS smoke | `docs/vps-important-commands.md` §13 | services healthy, networks correct, API ready, site 200 |

Covered behaviours include: anonymous GitHub archive import, human-label slug normalisation, seeded-module
registry backfill, cascade module deletion, published/draft preservation and startup status reconciliation,
owner scoping (404 for foreign ids), the concurrency gate, ticket single-use, reconnect behaviour, compose
checks that ignore the shell's working directory, the terminal heartbeat, guide-only steps, stale-session
release and listing-cache invalidation.

---

## 16. Content inventory (shipped in `content/labs/**`)

26 labs, 5 modules. `steps` = spec steps, `checks` = registered check ids referenced by the spec.

| Module | Lab id | Title | Profile | Steps | Checks |
|---|---|---|---|---|---|
| `linux` | `linux-files-and-directories` | Linux Fundamentals — Files, Directories and Navigation | `linux-basic` | 4 | 5 |
| `linux` | `linux-mastering-linux-file-system-navigation` | Mastering Linux File System Navigation | `linux-basic` | 7 | 3 |
| `linux` | `linux-user-and-group-management` | Linux User and Group Management | `linux-basic` | 4 | 3 |
| `linux` | `linux-user-account-management-in-linux` | User Account Management in Linux | `linux-basic` | 11 | 5 |
| `linux` | `linux-managing-sudo-access-for-system-administrati` | Managing Sudo Access for System Administration | `linux-basic` | 11 | 3 |
| `linux` | `linux-understanding-etc-skel-in-linux` | Understanding `/etc/skel/` in Linux | `linux-basic` | 8 | 6 |
| `linux` | `linux-user-modification` | Linux User Modification | `linux-basic` | 7 | 3 |
| `linux` | `linux-mastering-linux-file-permissions` | Mastering Linux File Permissions | `linux-basic` | 9 | 12 |
| `linux` | `linux-performance-analysis` | Linux Performance Analysis | `linux-basic` | 13 | 2 |
| `linux` | `linux-system-logging-and-monitoring` | System Logging and Monitoring | `linux-basic` | 9 | 1 |
| `basic-docker-concepts` | `docker-running-an-nginx-web-server-in-a-docker-cont` | Running an NGINX Web Server in a Docker Container | `docker-basic` | 5 | 4 |
| `basic-docker-concepts` | `docker-the-lifecycle-of-a-container` | The Lifecycle of a Container | `docker-basic` | 9 | 4 |
| `basic-docker-concepts` | `docker-differentiating-docker-stop-vs-kill` | Differentiating Docker `stop` vs `kill` | `docker-basic` | 5 | 2 |
| `basic-docker-concepts` | `docker-container-restart-policies` | Docker Container Restart Policies | `docker-basic` | 4 | 4 |
| `basic-docker-concepts` | `docker-automatic-restart-of-docker-containers` | Automatic Restart of Docker Containers | `docker-basic` | 6 | 1 |
| `docker-compose` | `docker-introduction-to-docker-compose` | Introduction to Docker Compose | `docker-basic` | 6 | 4 |
| `docker-compose` | `docker-deploy-the-multi-container-application-using` | Deploy the multi-container application using Docker Compose | `docker-basic` | 8 | 2 |
| `kubernetes` | `create-and-execute-commands-in-a-pod` | Creating and Executing Commands in a Kubernetes Pod | `linux-basic` | 4 | 6 |
| `aws` | `aws-creating-an-eks-cluster-and-node-group-using` | Creating an EKS Cluster and Node Group Using the AWS Management Console | `linux-basic` | 12 | 0 |
| `aws` | `aws-deploying-a-full-stack-application-on-eks` | Deploying a Full-Stack Application on EKS | `linux-basic` | 17 | 0 |
| `aws` | `aws-deploying-an-eks-cluster-and-pac-man-web-app` | Deploying an EKS Cluster and Pac-Man Web Application | `linux-basic` | 9 | 0 |
| `aws` | `aws-deploying-e-commerce-microservices-on-eks` | Deploying E-commerce Microservices on EKS | `linux-basic` | 18 | 0 |
| `aws` | `aws-eks-with-aws-load-balancers-classic-load-bal` | EKS with AWS Load Balancers: Classic Load Balancer | `linux-basic` | 7 | 0 |
| `aws` | `aws-eks-with-aws-load-balancers-network-load-bal` | EKS with AWS Load Balancers: Network Load Balancer | `linux-basic` | 6 | 0 |
| `aws` | `aws-monitoring-aws-eks-using-prometheus-and-graf` | Monitoring AWS EKS Using Prometheus and Grafana | `linux-basic` | 16 | 0 |
| `aws` | `aws-setting-up-an-amazon-eks-cluster-and-node-gr` | Setting Up an Amazon EKS Cluster and Node Group Using `eksctl` | `linux-basic` | 11 | 0 |

Notes:

- The **AWS** and **Kubernetes** labs are guide-only for verification: the AWS specs reference zero checks, and
  the Kubernetes pack has no approved `k8s-*` profile, so its checks fail honestly rather than faking a pass.
  Both render as "Reading step" in the UI.
- The Kubernetes lab declares `linux-basic`, so `kubectl` is absent in the container.
- `docker-basic` labs are the **only** privileged profile; they still publish no ports and mount nothing from
  the host.

---

## 17. Repository layout

```
puku-labs/
├─ frontend/                  Vite React TS
│   ├─ src/components/        AppShell, LoginCard + AuthGate, Icon, ModuleLogo
│   ├─ src/grid/              LabGroupsPage, ModulePage, LabCard, LabDetailsPage
│   ├─ src/workspace/         LabWorkspace, GuidePane, BlockRenderer, Exhibit, AiPanel(+Host),
│   │                         ToolRail, TimerPill, EditorPane, markdown, blocks/{CodeBlock,CheckCard,QuizBlock}
│   ├─ src/terminal/          TerminalPane (xterm + WS)
│   ├─ src/exhibits/          primitives.tsx, registry.ts, linux/{filesystem-tree,create-file,permissions}
│   ├─ src/admin/             AdminPage + admin.css
│   ├─ src/{home,progress,report,preview,theme,state,api,styles}/
│   ├─ public/logos/*.svg     module logos
│   ├─ public/labs/**         per-step animated SVG diagrams
│   ├─ nginx.conf, Dockerfile, index.html
├─ backend/                   FastAPI (§6.2)
│   ├─ app/…                  see §6.2
│   ├─ tests/                 unit + API + WS + live-Docker
│   ├─ Dockerfile, requirements.txt
├─ content/labs/<category>/<lab>/lab.yaml   first-run seed only (§4.1)
├─ spikes/                    lab images: Dockerfile.linux-basic, Dockerfile.docker-basic,
│                             docker-basic-entrypoint.sh, puku-activate-server.sh, bashrc-color.sh
├─ scripts/                   generate_lab_diagrams.py (per-step animated SVGs, both trees)
├─ diagrams/                  01…18 SVGs + generate_diagrams.py
├─ deploy/nginx/labs.kubijatra.com.conf
├─ docs/                      00–05, 18, design-system, svg-exhibits,
│                             vps-configuration, vps-important-commands,
│                             system-design-and-interview-guide,
│                             and the Markdown lab sources (Linux / Docker / AWS EKS Labs)
├─ docker-compose.yml
├─ .env.example               names only; values live on the server (chmod 600)
├─ IMPLEMENTATION-PLAN.md     the original blueprint
├─ <two>.webp                 production reference screenshots (§0A.1)
└─ <plan prompt>.md, <design proposal>.pdf   the source documents the plan was built from
```

---

## 18. Assumptions, open questions and known gaps

| # | Item | Status |
|---|---|---|
| 1 | Production verification of `71fc1bf` on the VPS | **[Not verified]** — run `docs/vps-configuration.md` §C |
| 2 | `puku-lab-net` / `puku-net` internal flags | **verified 2026-12-25**: `puku-lab-net` true, `puku-net` false |
| 3 | Production accent: periwinkle tokens vs the violet gradient in the screenshots | open — ADR-006 |
| 4 | `docker-basic` privileged DinD deviation | implemented; ADR not yet written |
| 5 | Should Docker labs use `docker-basic` rather than `linux-basic`? | decision pending (specs already say `docker-basic`) |
| 6 | Terminal `whoami` returning `root` instead of `student` | open investigation |
| 7 | AI token accounting and `AI_DAILY_TOKEN_BUDGET` enforcement | columns exist, not populated / not enforced |
| 8 | No CSRF token, no login rate limiting, no server-side session revocation | MVP gaps (§7) |
| 9 | Guide-only, stale-session and listing-cache tests | now covered (`test_checks_and_ai.py`, `test_api.py`) |
| 10 | `.env.example`, README and API/testing docs | partially stale — this README is the current reference |
| 11 | Remaining Linux / Docker / AWS lab specs and manual checks | incomplete |
| 12 | Mass deletion of `frontend/public/labs/**/images/**` in `34c381c` | needs review |
| 13 | Frontend markdown-test OOM | resolved — `markdown.tsx` is committed and `markdown.test.tsx` passes 4/4 |
| 14 | Should the root `README.md` of `mdtareqhasan/poridhi-lab` be excluded from import? | decision pending |
| 15 | Header running-lab pill; streak / XP / bell values | placeholders, not wired to the API |
| 16 | Real Poridhi SSO; Puku editor depth; per-lab VMs; multiple concurrent sessions | post-MVP |

---

*End of README. Any claim here can be checked against the file named in its section. For workflows, scaling,
security hardening and interview questions see `docs/system-design-and-interview-guide.md`; for operations see
`docs/vps-important-commands.md` and `docs/vps-configuration.md`.*
