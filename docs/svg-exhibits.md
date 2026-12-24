# SVG exhibits (§5)

Feluda-style interactive diagrams: a stepper, a visual stage, a per-step side panel with two witnesses,
a caption that admits the model is simplified, and an sr-only text version of the whole exhibit.

## Files

| Path | Role |
|---|---|
| `frontend/src/exhibits/primitives.tsx` | generic primitives only: `Zone`, `Chip`, `FlowArrow`, `DevFigure`, `BrowserWindow`, `ServerPanel`, `FolderBox`, `FileBox`, `HatchBg`, `ExhibitDefs` |
| `frontend/src/exhibits/linux/*.tsx` | the MVP lab's exhibits (data + `Stage`) |
| `frontend/src/exhibits/registry.ts` | `id → ExhibitDef`; content references exhibits by id only |
| `frontend/src/workspace/Exhibit.tsx` | the stepper component (§5.3) |

Technology-specific shapes and icons belong in that lab's exhibit file, never in core primitives — that
is what keeps the renderer usable for a networking or Kubernetes lab unchanged.

## Visual rules (§5.2)

Canvas 800×440, hatch background `#151614` with `#2A2C28` dots on a 24 px grid. Nested containment zones
use `rx=14`, stroke 2.2, `stroke-dasharray: 9 6`, fill at 13 %: outer = warning `#E8B187`, middle =
success `#94C7A0`, inner = accent `#B0B3FC`, danger = `#FF9198`. Labels use a halo
(`paint-order: stroke fill`) so they stay readable over zones. The only animations are `blink`, `pop`
and `dashmove`; `prefers-reduced-motion` turns the exhibit into a static stepped poster. Light theme
keeps the dark figure panel.

## Interaction (§5.3)

Header: `Exhibit <letter>`, title, Play/Pause, Back, Next, step dots, `n / N`. Keyboard `←`/`→` while
the panel is focused. Autoplay advances every ~2.8 s and pauses on hover or focus, and is unavailable
under reduced motion. Below the stage: step title, narration, and the witnesses table (e.g.
"what you type" / "what the environment sees"). `textVersion` narrates the whole exhibit for screen
readers and doubles as the poster alt text.

## MVP exhibits

| id | Letter | Teaches |
|---|---|---|
| `filesystem-tree` | A | root → `/home/student` → `/tmp`; `pwd`, `cd`, `ls` |
| `create-file` | B | `mkdir`, `touch`, the `>` redirect, then `cat` |
| `permissions` | C | reading a mode from `ls -l` and mapping it to octal 644 |

Pod exhibits E1–E7 (§5.4) stay post-MVP: they migrate with the future Kubernetes lab through this same
component. Documentation exhibits A–H (§5.5) teach platform concepts and are authored with the same
primitives.

## Lab animated diagrams (static SVG, AWS pattern)

Module labs under `content/labs/<module>/<id>/` (docker, linux) carry one animated SVG per step in
`images/animated/step-<n>-<slug>.svg` — named components (FILE / ENGINE / STORAGE / CONTAINER / NETWORK /
SECURITY / PROCESS / ACTOR / RESULT) with concrete details (paths, ports, image names, users, modes),
labelled flows with moving dots, a summary pill, the step's command in an action bar, and a takeaway caption.
Original lab screenshots are preserved next to them in `images/original/`. The same files are mirrored to
`frontend/public/labs/...` (Vite serves `/labs/...`).

Regenerate (never hand-edit a generated SVG): `python scripts/generate_lab_diagrams.py`
(entities and archetypes per topic live in that script; layout slots are fixed-grid so nothing overlaps).
AWS labs keep their hand-authored diagrams in `images/animated/` the same way; Kubernetes Pod keeps E1–E7.

## Definition of done (§5.7)

☐ viewBox 800×440 with hatch bg and exact zone colours · ☐ halo labels readable at 360 px ·
☐ every step has narration + witnesses + valid highlight ids · ☐ `textVersion` narrates the exhibit ·
☐ keyboard and buttons operable with visible focus · ☐ reduced motion = static poster ·
☐ dark figure panel kept in light theme · ☐ no external fonts or network assets inside the SVG.
