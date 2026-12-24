# 01 · Architecture

Three tiers: a Vite React SPA, a FastAPI backend, and one disposable lab container per session.

```mermaid
flowchart TB
  FE["Frontend (Vite React SPA)"] -->|REST /api| BE["Backend (FastAPI)"]
  FE -->|WS /ws ticket| GW["Terminal WS gateway"]
  BE --> SM["Session Manager"]
  BE --> VER["Verification engine"]
  BE --> AIO["AI orchestrator"]
  SM -->|create / remove| GW2["docker gateway"]
  GW2 --> LAB["Restricted lab container<br/>puku-net, no published ports"]
  GW -->|exec PTY| LAB
  VER -->|fixed-argv exec, 10s timeout| LAB
  BE --> DB[("SQLite → PostgreSQL")]
  AIO --> PROV["AI provider adapter"]
  FE --> SPEC[("Spec store<br/>versioned YAML")]
```

## Modules and contracts

| Module | Responsibility |
|---|---|
| `frontend/src/grid` | module grid (S5), lab details |
| `frontend/src/workspace` | guide pane, block renderer, terminal, AI panel, check card |
| `frontend/src/exhibits` | exhibit primitives + per-lab exhibits |
| `backend/app/routers` | auth, labs/spec, sessions, checks, AI, quiz, report, publish |
| `backend/app/services/session_manager.py` | provision → ready → reap; startup reconciliation |
| `backend/app/services/docker_gateway.py` | the only module importing the Docker SDK |
| `backend/app/services/verification.py` | runs a step's checks, persists evidence and attempts |
| `backend/app/services/ai_context.py` | abstract, redacted, truncated context builder |
| `backend/app/checks/registry.py` | allow-listed check ids → fixed argv |
| `backend/app/content` | spec schema, loader, README importer |

## The seams that matter

- **Verification is the only authority.** AI never passes a step; a check error is a FAIL.
- **Content never executes.** A `command` block's Run button types text into an already-running session.
- **Docker access is confined.** Only `docker_gateway.py` talks to the engine; lab containers get no
  socket, no published ports, and an internal network.
- **Environment profiles are server-side.** Content declares `environment.profile: <id>` only.
- **Owner scoping is total.** A foreign session id returns 404, never 403.
