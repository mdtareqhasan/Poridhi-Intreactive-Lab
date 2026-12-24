# Design system (§2)

Dark-first, warm-neutral surfaces, soft periwinkle accent, sharp corners. Every value below is the
one implemented in `frontend/src/theme/tokens.css` — the CSS is the contract, this page explains it.

## Tokens

Dark is the default on `:root`; `[data-theme='light']` overrides. `poridhi-theme` in
`localStorage` persists the choice, and a blocking inline script in `index.html` sets
`data-theme` before first paint so there is no flash.

| Role | Dark | Light |
|---|---|---|
| frame / window / card | `#080907` / `#0f100e` / `#171815` | `#ecece6` / `#f7f7f3` / `#ffffff` |
| raised / pill / terminal | `#1c1d1a` / `#22231f` / `#0b0c0a` | `#f0f0eb` / `#e7e7e0` / `#efefea` |
| line / line-soft / line-strong | `#24261f` / `#1c1e19` / `#34362e` | `#e2e3dc` / `#e8e8e2` / `#cfd0c7` |
| ink 1–4 | `#eeeee5` `#c8cbbe` `#9da193` `#8d9084` | `#16170f` `#3a3c33` `#575a50` `#5f6257` |
| accent / hover / on-accent / tint | `#b0b3fc` / `#9ea2f7` / `#242449` / `#1a1a2b` | `#4f54c9` / `#4347b8` / `#ffffff` / `#e9e9fc` |
| success / warning / danger | `#94c7a0` / `#e8b187` / `#ff9198` | `#1e6b36` / `#8a4a0e` / `#b0202f` |

Shape + motion: app radius 2 px, controls 4 px, figures 6 px, SVG zones 14 px;
`--ease-out-soft: cubic-bezier(.22,1,.36,1)`; entrance = fade + `translateY(14px)`; `prefers-reduced-motion`
kills all animation and transition.

## Typography

Inter/Inter Tight for UI and display, JetBrains Mono (TX-02 when licensed) for numbers, timers, code and
micro labels. Module `<h1>` 26→32 px at weight 500; guide `<h1>` 24→28 px weight 600; guide `<h2>` 19 px
with a bottom border and a hover `#`; body 14/23. Uppercase micro labels are 11 px mono, `letter-spacing:.1em`.

## Component anatomy (as built)

- **App header** — 56 px, sticky, blurred `window/90`; nav items with 15 px icons; right cluster holds
  search, streak, XP, theme toggle, bell badge and avatar.
- **Module page** — breadcrumb, mono module chip, `<h1>`, meta row (labs, 120/160 px progress bar,
  machine-time meta), search field, Grid/Canvas segmented control, card grid (1→2→3→4 columns) plus the
  MODULES sidebar on `xl`.
- **Lab card** — 110 px banner with cursor-tracked spotlight (`--mx/--my`), mono wordmark that scales 1.06
  on hover, `NN · NEXT` eyebrow, duration; level chip, stats row, Details + Start lab actions. Only the
  NEXT card uses the solid accent button.
- **Workspace header** — 44 px, back link, breadcrumb, timer pill (mono, bar fills from server `endsAt`,
  warning pulse under 10 %), theme radiogroup.
- **Tool rail** — 52 px on `lg+`: guide, load balancer (post-MVP), terminal (active by default), Puku
  editor mark, cloud tray, AI toggle; End session at the bottom with a danger hover.
- **Guide pane** — 44 px header with Expand, 40 px progress strip (`0/3`, status text, step ticks), prose
  column. Code blocks carry a header strip (language, Run, Copy); Run only types into a running session.
- **Verification Status card** — per step: `Verification Status:` + status chip (`Not Started` /
  `In Progress` / `Verification Passed`) + Verify, then `Objectives & Commands`, then collapsible
  per-check evidence after a run.
- **Terminal pane** — tab strip (Terminal / Puku editor / session status), xterm surface on `terminal`
  bg, footer with the profile's display label from the server and the "lab time counts only while the
  environment runs" note.
- **Puku AI Assistant** — docked third column at `xl+`, overlay below; Explain/Hint/Debug tabs, chat
  bubbles, contextual suggestion chips, pinned `Ask Puku AI…` input. Suggested code blocks are shown
  with an explicit "never auto-run" note.

## Accessibility (part of the look, not an add-on)

`:focus-visible` outline in accent, accent `::selection`, a skip link in the shell, real `<button>`s
with aria labels, `aria-pressed`/`aria-selected` on toggles, `role="status"` for toasts, and sr-only
text equivalents for every exhibit.
