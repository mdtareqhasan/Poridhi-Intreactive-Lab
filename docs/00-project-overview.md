# 00 · Project overview

An AI-powered interactive learning platform. The loop (S2):

1. Student picks a lab from the module grid.
2. Student activates an isolated lab environment (one restricted container).
3. Student follows the guide and runs commands in the browser terminal.
4. **Check my work** — the Verification Engine inspects the real environment and returns evidence.
5. On failure, AI Debug reads the real error and the last check evidence; the student retries.
6. On completion: a lab report plus a separate concept check. Completion ≠ understanding.

## Governing scope (§0B)

The product is a **technology-independent** learning hub, not a Kubernetes platform. Lab categories are
open slugs; the renderer, schema, verification and AI context speak only in abstract terms (lab spec +
blocks, step, check id, session, environment profile id). Technology specifics live in exactly three
places:

- lab content under `content/labs/<category>/<lab-id>/`
- server-side environment profiles (`backend/app/services/profiles.py`)
- registered check implementations (`backend/app/checks/registry.py`)

**MVP is one beginner Linux lab, end to end.** Docker and Kubernetes labs are post-MVP and each needs
its own feasibility gate (ADR) before any lab using that profile may be published.

## Scope table

| Capability | MVP | Post-MVP |
|---|---|---|
| Module lab grid (S5) | ✅ | Canvas view, exam/retake states |
| Workspace: guide + terminal + editor tabs (S4) | ✅ terminal; Puku editor = file viewer | full editor, cloud tray, databases, IAM panels |
| Versioned YAML lab spec + block renderer (§4) | ✅ | visual authoring UI |
| One sample lab: beginner Linux | ✅ | Docker lab, then Kubernetes Pod lab (S3) |
| Per-session restricted environment | ✅ 1 concurrent, `linux-basic` | more profiles, more concurrency, AWS sandbox |
| Verification engine (allow-listed checks) | ✅ 5 Linux checks | further check packs per category |
| AI Explain / Hint / Debug | ✅ via provider adapter | streaming, MCP server |
| Progress, lab report, concept check | ✅ | instructor analytics |
| Interactive SVG exhibits | ✅ 3 Linux exhibits | Pod E1–E7, docs exhibits A–H |
| Auth | demo local accounts behind `AuthProvider` | real SSO |
