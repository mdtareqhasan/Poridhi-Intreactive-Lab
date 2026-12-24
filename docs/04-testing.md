# 04 · Testing and verification

## What was run and what it proved

| Suite | Command | Result |
|---|---|---|
| Backend unit + API + WS + live Docker | `$env:PYTHONPATH="backend"; python -m pytest backend/tests -q` | 48 passed, exit 0 |
| Live Docker E2E alone | `python -m pytest backend/tests/test_live_docker.py -q` | 1 passed (real container) |
| Frontend renderer tests | `cd frontend; npx vitest run` | 9 passed |
| Frontend typecheck + build | `cd frontend; npm run build` | clean, 519 kB bundle |

The live test exercises the real loop: `POST /api/sessions` → restricted container created on
`puku-net` (hardening read back from `docker inspect`), a check that must **fail** before the
prerequisite exists and **pass** after, then `POST /end` removing the container.

## Coverage by area

**Schema + content** — the spec rejects an `image` field inside `environment` (profile reference only),
rejects a non-slug id, validates the MVP lab, asserts every referenced check id is registered, and
validates a fixture spec in a **fictional second category** (`networking`) to prove the core is
technology-independent.

**API security** — 401 without a session, 404 for another user's session on read/ticket/end/report,
403 for a student on publish, 409 for the single-concurrency rule and for re-publishing a version.

**Checks** — pass and fail fixtures per check, a timeout reported as FAIL (never a silent pass), an
unknown check id failing explicitly, and `run_checks` returning every result when one fails.

**AI trust boundary** — secrets redacted, terminal excerpt truncated, history capped at 10 turns, an
injection attempt flagged, and Debug quoting it as evidence while never emitting it as `code`.
A provider that raises returns 503 **and does not block the verification endpoint**.

**Terminal WS** — ticket single-use, bound to session and user, malformed and oversized frames
rejected, output chunked, wrong user and bad ticket rejected on connect.

**Test isolation** — the backend tests share one SQLite file per run, so two seams are pinned in the
tests rather than in production code: the check tests' `exec_argv` fakes accept the `workdir` keyword
the registry now passes, and the live Docker test ends sessions left `running` by earlier fake-container
tests (the one-concurrent-session rule correctly answers 409 otherwise).

**Frontend** — every MVP block type renders through the registry; an unknown block type renders an
explicit card carrying the type and spec version; a `command` block never writes to the terminal on
render and does not write at all when no session is running; markdown renders code and bold as real
elements and never inserts markup from the source text.

## Known warnings in the passing run

`StarletteDeprecationWarning` for `httpx` with the Starlette test client — it does not affect
results. The `live` marker is registered in `backend/pytest.ini`, so the unknown-mark warning is gone.

## Not covered yet

- No login or sign-up screen exists in the frontend yet: `/app/*` and `/lab/*` call the API and
  surface the `401` message. The browser shots were taken with a session cookie minted through
  `POST /api/auth/login`; every workspace screenshot says "Could not load lab groups: Not authenticated".
- The workspace goroutine that pumps PTY output under load (backpressure) is implemented but only unit
  tested at the chunking layer.
- Screenshot comparison against S4/S5 at 1440×900 and 390×844, and the keyboard-only / reduced-motion
  passes for exhibits, are manual checklist items.
- The 2-hour soak and the before/after `docker ps` diff against existing services belong to the VPS
  deployment (Phase 7) and were not executed here.
