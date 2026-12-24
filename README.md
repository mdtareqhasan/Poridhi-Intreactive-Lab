# Puku Interactive Learning Hub — MVP

A technology-independent interactive learning platform: students pick a lab, activate an isolated
environment, follow a data-driven guide, run commands in a browser terminal, and verify their work
against the **real** environment.

Built to `IMPLEMENTATION-PLAN.md` (phases 0–7). The MVP demo lab is a beginner Linux lab; the core
renderer, schema, verification and AI contracts are category-agnostic, so a networking, Docker or
Kubernetes lab is content + a profile + a check pack — no core change.

## What exists

| Layer | Path | Notes |
|---|---|---|
| Design system + shell | `frontend/src/theme`, `components/AppShell.tsx` | §2.2 dark/light tokens, 56 px header, module grid, lab details |
| Lab workspace | `frontend/src/workspace` | guide + xterm terminal + docked AI panel (S7b three columns), timer pill, tool rail, check card |
| Exhibits | `frontend/src/exhibits` | generic SVG primitives + 3 interactive Linux exhibits (stepper, witnesses, sr-only text) |
| Content | `content/labs/linux/linux-files-and-directories/lab.yaml` | versioned spec, checks referenced by id only |
| API | `backend/app` | FastAPI: auth, labs/spec, sessions, checks, AI, quiz, report, publish |
| Execution | `backend/app/services/docker_gateway.py` | one restricted container per session on `puku-net` |
| Verification | `backend/app/checks/registry.py` | the only place a lab container is exec'd; fixed argv |
| Docs | `docs/` | design system, SVG exhibits, ADRs, ops, testing |

## Run locally

```powershell
# 1. lab image + isolated network
docker build -t puku-linux-basic:dev -f spikes/Dockerfile.linux-basic spikes
docker network create --driver bridge --internal puku-net

# 2. backend
python -m pip install -r backend/requirements.txt
$env:PYTHONPATH="backend"; $env:DATABASE_URL="sqlite:///./puku.db"
python -m uvicorn app.main:app --port 18081 --reload

# 3. frontend (proxies /api and /ws to :18081)
cd frontend; npm install; npm run dev      # http://localhost:15174
```

Create an account at `/api/auth/register` (cookie session), then open
`http://localhost:15174/app/lab-groups`.

## Test

```powershell
$env:PYTHONPATH="backend"; python -m pytest backend/tests -q     # unit + API + WS
cd frontend; npm.cmd test; npm.cmd run build                       # renderer + typecheck
```

`backend/tests/test_live_docker.py` exercises the full loop against a real container and is skipped
when no Docker daemon or `puku-linux-basic:dev` image is available.

## Non-negotiables carried from the plan

- No arbitrary shell/Python from lab content: content references **check ids**, argv lives in code.
- AI is advisory; only `checks/registry.py` can pass a step.
- Lab containers get no docker socket, no published ports, read-only rootfs, cap drop ALL.
- One concurrent lab session in the MVP (enforced server-side, 409 otherwise).
