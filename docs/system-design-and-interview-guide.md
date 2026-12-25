# Puku Interactive Learning Hub — complete system design, workflow and interview guide

Single-document reference for the whole MVP: architecture, every runtime flow, how the VPS
is wired, how the browser terminal is connected, how the database and the AI assistant are
connected, how verification and reports work, and how to scale and harden the platform.

Every claim below is taken from the repository at `b58f3f9` unless it is explicitly marked
**Not verified** (needs a live VPS check) or **Proposal** (design idea, not implemented).

---

## 1. What the product is

A technology-independent interactive learning platform. A student:

1. signs in, sees a grid of modules and labs;
2. opens a lab, reads a data-driven guide, and presses **Activate lab**;
3. gets a real, isolated Linux (or Docker-in-Docker) container;
4. types commands in a browser terminal;
5. presses **Verify**; server-side checks run inside the container and decide pass/fail;
6. asks an advisory AI assistant for hints/explanations/debug help;
7. finishes the lab and sees a report with per-step status, attempts, time and quiz score.

The same core serves Linux, Docker, Kubernetes and AWS content. A new category is
**content + a server-side profile + a check pack** — no core code change.

---

## 2. High-level architecture

```mermaid
flowchart TB
  Browser["Browser<br/>React SPA (Vite)"]
  Nginx["Host nginx<br/>labs.kubijatra.com"]
  FE["frontend container<br/>nginx:alpine · 127.0.0.1:15174"]
  BE["backend container<br/>FastAPI · 127.0.0.1:18081"]
  DB[("SQLite WAL<br/>/data/puku.db<br/>volume puku-data")]
  Store[("spec-store<br/>/data/spec-store")]
  Docker["Host Docker Engine<br/>/var/run/docker.sock"]
  Lab["Lab container<br/>read-only, no ports, no socket"]
  AI["AI provider<br/>primary → backup → local"]
  GH["GitHub<br/>API or codeload tarball"]

  Browser -->|HTTPS| Nginx
  Nginx -->|/| FE
  Nginx -->|/api| BE
  Nginx -->|/ws upgrade| BE
  BE --> DB
  BE --> Store
  BE -->|docker SDK| Docker
  Docker --> Lab
  BE -->|HTTPS| AI
  BE -->|HTTPS| GH
```

Four moving parts, and the trust boundaries between them:

| Boundary | Rule |
|---|---|
| Browser ↔ backend | Everything is authenticated by a signed `httpOnly` cookie. Owner-scoped: a foreign session id returns **404**, never 403. |
| Backend ↔ Docker | Only `backend/app/services/docker_gateway.py` imports the Docker SDK. |
| Backend ↔ lab container | Fixed argv only, never a shell string from content. |
| Lab container ↔ host | No Docker socket, no published ports, no host bind mounts, internal network. |
| Content ↔ code | Content references a profile **id** and check **ids** only. The image, user, limits, argv and expectations live in server code. |

---

## 3. Repository map

| Path | Responsibility |
|---|---|
| `frontend/src/grid` | module grid, lab details |
| `frontend/src/workspace` | guide pane, block renderer, verify card, AI panel |
| `frontend/src/terminal/TerminalPane.tsx` | xterm.js + WebSocket client, ticket fetch, reconnect backoff |
| `frontend/src/admin` | admin panel: modules, labs, users, import, edit/delete/reorder |
| `backend/app/main.py` | FastAPI app, lifespan (DB init, seed, reconcile, reaper) |
| `backend/app/config.py` | all environment settings |
| `backend/app/db.py` | SQLAlchemy engine, SQLite WAL pragmas, column migrations |
| `backend/app/models.py` | ORM models (12 tables) |
| `backend/app/auth.py` | PBKDF2 passwords, HMAC-signed cookie, role guards |
| `backend/app/routers/auth.py` | register / login / logout / me |
| `backend/app/routers/labs.py` | grid, lab details, spec |
| `backend/app/routers/sessions.py` | session lifecycle, checks, AI, quiz, report, progress, leaderboard |
| `backend/app/routers/content.py` | admin authoring, publish, modules, assets, Markdown/GitHub import |
| `backend/app/routers/ws.py` | terminal WebSocket |
| `backend/app/services/profiles.py` | server-side environment profiles |
| `backend/app/services/docker_gateway.py` | the only Docker SDK module: create/exec/PTY/remove |
| `backend/app/services/session_manager.py` | provision → ready → end → reap, startup reconciliation |
| `backend/app/services/pty_manager.py` | one backend-owned persistent PTY per session |
| `backend/app/services/terminal_gateway.py` | HMAC single-use tickets, frame parsing |
| `backend/app/services/verification.py` | runs checks, stores evidence, updates progress |
| `backend/app/checks/registry.py` | check id → fixed argv + expectation |
| `backend/app/services/ai_context.py` | AI context: truncated, redacted, injection-flagged |
| `backend/app/services/ai_provider.py` | provider selection + deterministic local provider |
| `backend/app/services/http_provider.py` | OpenAI-compatible HTTP adapter with backup fallback |
| `backend/app/services/documents.py` | DB-backed lab documents, modules, assets, publish, status reconciliation |
| `backend/app/services/catalog.py` | grid listing with cache, spec resolution |
| `backend/app/content/` | YAML schema, loader, Markdown importer, GitHub importer |
| `docker-compose.yml`, `deploy/nginx/`, `spikes/Dockerfile.*` | deployment |

---

## 4. Data model

```mermaid
erDiagram
  User ||--o{ SessionRow : owns
  Lab ||--o{ LabVersion : "published snapshots"
  Lab ||--o{ SessionRow : "started from"
  SessionRow ||--o{ StepProgress : "one per step"
  SessionRow ||--o{ CheckResultRow : "evidence"
  SessionRow ||--o{ AiMessageRow : "chat"
  SessionRow ||--o{ QuizAttemptRow : "quiz"
  SessionRow ||--o| ReportRow : "summary"
  LabModule ||..o{ Lab : "module slug"
  Lab ||--o{ LabDocument : "yaml"
  Lab ||--o{ LabAsset : "images"
```

| Table | Purpose | Key columns |
|---|---|---|
| `users` | accounts | `id`, `email` (unique), `password_hash`, `role` (`student` / `author` / `admin`) |
| `lab_modules` | module cards, incl. empty modules | `id`, `title`, `category`, `order_hint` |
| `labs` | catalogue row used by the grid | `id`, `slug`, `title`, `category`, `module`, `level`, `duration_min`, `order_hint` |
| `lab_documents` | **the** lab source of truth (YAML in DB) | `id`, `yaml_text`, `status` (`draft`/`published`), `sha256`, `updated_by` |
| `lab_versions` | immutable published snapshots | `lab_id`, `version`, `spec_path`, `sha256`, `published_by` |
| `lab_assets` | uploaded images/diagrams (bytes in DB) | `lab_id`, `filename`, `content_type`, `data` |
| `sessions` | the hub table | `user_id`, `lab_id`, `lab_version`, `state`, `container_ref`, `pty_exec_id`, `machine`, `vm_ip`, `ends_at`, `started_at`, `ended_at`, `last_seen_at`, `error` |
| `step_progress` | per-step status | `session_id`, `step_id`, `status`, `attempts`, `started_at`, `passed_at` |
| `check_results` | verification evidence | `session_id`, `step_id`, `check_id`, `status`, `evidence_json`, `attempt` |
| `ai_messages` | AI conversation | `session_id`, `mode`, `role`, `content_json` |
| `quiz_attempts` | quiz answers | `session_id`, `block_id`, `answers_json`, `score` |
| `reports` | one summary per session | `session_id` (unique), `summary_json`, `concept_score` |

Notes that matter in practice:

- **The DB is the source of truth for content.** `content/labs/**` on disk is only a
  first-run seed; it never overwrites a document edited in the admin panel.
- `updated_by` distinguishes imported/admin-authored documents from seeded rows (null).
- Timestamps go through `UTCDateTime`, so SQLite (naive storage) and PostgreSQL behave the
  same and subtraction never raises.
- SQLite runs with `journal_mode=WAL` and `busy_timeout=5000` so the reaper, WebSocket
  connects and checks can write concurrently.

---

## 5. Authentication and authorization

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as FastAPI auth
  participant D as Database
  B->>A: POST /api/auth/login {email, password}
  A->>D: SELECT user WHERE email = ?
  A->>A: PBKDF2-HMAC-SHA256 (120k iter) verify
  A-->>B: 200 + Set-Cookie puku_session (httpOnly, SameSite=Lax, Secure in production)
  B->>A: GET /api/lab-groups (cookie)
  A->>A: HMAC-verify cookie, check expiry
  A->>D: SELECT user WHERE id = ?
  A-->>B: 200 groups
```

| Concern | Implementation |
|---|---|
| Password storage | `pbkdf2$salt$digest`, 120 000 iterations, random 16-byte salt |
| Session cookie | `base64(user_id:expires).HMAC-SHA256(SESSION_SECRET)`, 7 days, `httpOnly`, `SameSite=Lax`, `Secure` when `APP_ENV=production` |
| Roles | `student`, `author`, `admin`; `require_author` gates every `/api/admin/**` route |
| Owner scoping | Session queries filter on `user_id`; a foreign id returns 404 |
| Demo accounts | `lab123@gmail.com` / `lab123` (student) and `admin123@gmail.com` / `admin123` (admin), seeded when `DEMO_SEED_ACCOUNTS=1` |
| Bootstrap admin | `ADMIN_EMAIL` + `ADMIN_PASSWORD`, created once on first start |

**Known limits (MVP):** the cookie is not revocable server-side (no session table), there is
no CSRF token (mitigated by `SameSite=Lax` + JSON-only endpoints), and there is no rate
limiting on login. See §15.

---

## 6. VPS topology — how everything is connected

```mermaid
flowchart LR
  DNS["labs.kubijatra.com"] --> N["host nginx<br/>:80 / :443 TLS"]
  N -->|"/ → 127.0.0.1:15174"| F["frontend container<br/>nginx:alpine"]
  N -->|"/api/ → 127.0.0.1:18081"| B["backend container<br/>uvicorn :8000"]
  N -->|"/ws/ upgrade"| B
  B -->|"volume puku-data"| V["/data/puku.db + spec-store"]
  B -->|"ro bind"| C["/opt/puku-labs/content"]
  B -->|"socket"| E["host Docker Engine"]
  E --> L1["lab container<br/>network puku-lab-net (internal)"]
  E --> L2["lab container (DinD)<br/>network puku-docker-net"]
```

| Layer | Detail |
|---|---|
| Host directory | `/opt/puku-labs` (git checkout + `.env` mode 600) |
| Compose project | `puku-labs` |
| Reverse proxy | one nginx server block `labs.kubijatra.com`; `/api/` read timeout 180 s, `/ws/` 3600 s; Certbot-managed TLS |
| Published binds | `127.0.0.1:15174` (frontend), `127.0.0.1:18081` (backend) — loopback only, so the internet reaches them **only** through nginx |
| Database | SQLite file inside the named volume `puku-data`, no host port |
| Docker access | backend mounts `/var/run/docker.sock`; it is the only component that does |
| Lab networks | `puku-lab-net` (internal, no egress) for `linux-basic`; `puku-docker-net` (egress) for `docker-basic`; `puku-net` (egress) for frontend ↔ backend only. Flags verified on the live host 2026-12-25. |
| Neighbours | Cou Bus Tracker app + Postgres stay untouched; never a global prune |

Live host values are recorded in `docs/vps-configuration.md` (§A baseline, §C re-capture
commands).

---

## 7. End-to-end workflow: activate a lab

```mermaid
sequenceDiagram
  participant B as Browser
  participant API as FastAPI
  participant SM as Session Manager
  participant DG as Docker gateway
  participant C as Lab container
  participant DB as Database

  B->>API: POST /api/sessions {labId}
  API->>DB: resolve spec (pinned version)
  API->>DB: reuse live session for same user+lab? (idempotent)
  API->>SM: release_stale_sessions(10 min grace)
  API->>SM: count_active_sessions() < LAB_MAX_CONCURRENT ?
  alt slot taken
    API-->>B: 409 "a lab session is already running"
  else free
    API->>DB: INSERT session state=requested, step_progress rows
    API->>DB: state=provisioning
    API->>SM: provision(profile_id from spec)
    SM->>DG: create_lab_container(profile, labels)
    DG->>C: docker run (read-only, cap drop, no ports, tmpfs)
    SM->>DG: wait_ready (probe, up to 180 s)
    DG->>C: exec probe argv
    SM->>DB: state=running, container_ref, machine, vm_ip, ends_at=+60 min
    API-->>B: 201 session JSON
  end
```

Failure handling: provisioning retries **once**; a failed container is removed before the
retry; after the second failure the session is `error` with a message. The concurrency gate
is server-side — the browser cannot bypass it.

---

## 8. How the terminal is connected

This is the part that is easiest to get wrong, so it is spelled out.

```mermaid
sequenceDiagram
  participant X as xterm.js (browser)
  participant API as FastAPI REST
  participant WS as FastAPI WebSocket
  participant PM as pty_manager
  participant DG as Docker gateway
  participant C as Lab container

  X->>API: POST /api/sessions/{id}/terminal-ticket (cookie)
  API->>API: owner check, state running/reconnecting, container alive?
  API-->>X: {ticket, wsPath, expiresInSec: 60}
  X->>WS: wss://…/ws/sessions/{id}/terminal?ticket=…
  WS->>WS: accept, read cookie → user id, session row must match user
  WS->>WS: consume_ticket (HMAC verify, expiry, single-use jti)
  WS->>DG: container_running(container_ref)
  WS->>PM: get_or_create(session_id, container_ref)
  PM->>DG: attach_pty → exec_create /bin/bash (tty, stdin)
  PM->>DG: exec_socket → exec_start(socket=True, tty=True)
  PM->>DG: exec_write("\n") to draw the first prompt
  PM-->>WS: subscriber queue (with 64 KiB replay buffer)
  WS-->>X: {"t":"state","state":"running"}
  X->>WS: {"t":"input","data":"ls\r"}
  WS->>PM: pty.write(bytes)
  PM->>C: socket sendall → bash
  C-->>PM: bytes
  PM-->>WS: queue chunk
  WS-->>X: {"t":"output","data":"…"}
```

### 8.1 The pieces

| Piece | File | What it does |
|---|---|---|
| Ticket mint | `services/terminal_gateway.py::issue_ticket` | `base64(session|user|expires|jti|HMAC-SHA256)`, 60 s TTL, `jti` stored in-process for single use |
| Ticket consume | `terminal_gateway.consume_ticket` | signature, session/user match, expiry, `jti` popped (replay → error) |
| Frame protocol | `terminal_gateway.parse_frame` / `chunk_output` | client `{"t":"input"}` / `{"t":"resize"}`; server `{"t":"output"}` / `{"t":"state"}` / `{"t":"error"}`; 16 KiB max input frame; 8 KiB output chunks |
| Persistent PTY | `services/pty_manager.py` | one exec + one socket per session, a daemon reader thread owns it, 64 KiB scrollback buffer, up to 512 subscriber queues, oldest-drop on full |
| Docker exec | `services/docker_gateway.attach_pty/exec_socket/exec_write/exec_read/exec_resize` | the raw socket is unwrapped (`_raw_socket`) because the SDK's buffered wrapper refused writes on the VPS unix transport |
| WebSocket route | `routers/ws.py` | auth prelude, ticket check, container-liveness check, two pumps (client→PTY, PTY→client), unsubscribe on disconnect |
| Browser client | `frontend/src/terminal/TerminalPane.tsx` | fetch ticket → `new WebSocket(wss://host + wsPath + ?ticket=…)` → exponential backoff reconnect (0.5 s → 8 s, max 5), stops on 4401/4409/4500 |

### 8.2 Why the PTY is backend-owned

Docker allows `exec_start` **once** per exec. Calling it again on a reconnect fails with
`exec … is already running`. So:

- the exec and socket are created exactly once per session;
- every WebSocket connect only **subscribes** to the output stream and replays the buffer;
- a browser refresh or a dropped socket leaves the shell running (`state` becomes
  `reconnecting`);
- the shell is killed only by `close_session` — session end, reaper, or container death.

Consequences: reconnecting does not spawn a second prompt, does not duplicate `bash`
processes, and the AI assistant can read the same terminal tail the student sees.

### 8.3 Idle-socket timeouts

The exec socket carries a ~60 s idle timeout. An idle shell is not EOF, so `exec_read`
treats a timeout as "retry" rather than "closed" — otherwise the terminal dropped every
minute. `close_exec` closes the socket and signals the exec PID with `SIGTERM` inside the
container so reconnects do not leak `bash` processes (which exhausted `pids_limit`).

---

## 9. How the database is connected

| Aspect | Detail |
|---|---|
| Engine | SQLAlchemy 2.x, `create_engine(DATABASE_URL)`, `sessionmaker(expire_on_commit=False)` |
| Production URL | `sqlite:////data/puku.db` inside the `puku-data` volume |
| Postgres path | change `DATABASE_URL`; `UTCDateTime` already keeps aware UTC on both engines. **Not verified** on a live Postgres. |
| Concurrency | `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, `check_same_thread=False` |
| Schema creation | `init_db()` → `Base.metadata.create_all` + `_add_missing_columns()` (adds `sessions.pty_exec_id` to an older DB) |
| Request scope | `get_db()` yields one session per request; WebSocket handlers open and close their own short-lived sessions |
| Seeding | lifespan → `catalog.seed_from_content()` → `documents.seed_documents()` (imports `content/labs/**`, backfills `lab_modules`, reconciles status) → `_seed_admin()` → `seed_demo_accounts()` |
| Content source of truth | `lab_documents.yaml_text`; `lab_versions` are immutable published snapshots; `spec-store` holds the snapshot files |

### 9.1 Publish and status reconciliation

```mermaid
flowchart TD
  Save["PUT /api/admin/labs/{id} (YAML)"] --> Validate["validate against content/schema.py"]
  Validate --> Hash["sha256(yaml_text)"]
  Hash --> Match{"matches a published snapshot?"}
  Match -->|yes| Pub["status = published"]
  Match -->|no| Draft["status = draft"]
  Pub --> Cache["catalog.invalidate_listing()"]
  Draft --> Cache
  Startup["backend start"] --> Reconcile["_reconcile_status(): compare every document hash to published snapshots"]
  Reconcile --> Pub
  Reconcile --> Draft
```

So a lab whose current YAML equals a published snapshot never shows as `draft`, while a
genuine edit becomes `draft` until it is published again.

### 9.2 Listing cache

`catalog.group_listing()` caches the grid for 60 s, keyed by a cheap fingerprint of
`labs`, `lab_documents`, `lab_versions` and `lab_modules`. Any admin write calls
`invalidate_listing()`. Parsed specs are cached per file by `(mtime_ns, size)`.

---

## 10. How verification works

```mermaid
sequenceDiagram
  participant B as Browser
  participant API as POST /api/sessions/{id}/checks
  participant V as verification.check_step
  participant R as checks/registry
  participant DG as Docker gateway
  participant C as Lab container
  participant DB as Database

  B->>API: {stepId}
  API->>API: owner check, session runnable, step exists
  API->>V: check_step(db, session, stepId, step.checks)
  V->>DB: attempts += 1, status in_progress, started_at
  alt step declares no check ids
    V-->>B: passed=false, manual=true, "reading step"
  else has check ids
    loop each check id
      V->>R: run_check(container_ref, check_id)
      R->>R: look up fixed argv + expectation (unknown id → fail)
      R->>DG: exec_argv(argv, timeout=10s, workdir)
      DG->>C: docker exec (no TTY, no shell string)
      C-->>DG: exit code + stdout/stderr
      DG-->>R: ExecResult (timeout → exit -1, stderr "timeout")
      R-->>V: CheckOutcome(pass|fail, evidence, reason)
    end
    V->>DB: INSERT check_results (evidence JSON)
    V->>DB: step_progress passed / failed
    V-->>B: {passed, attempt, results[{checkId,status,reason,evidence}]}
  end
```

Guarantees:

- **Only the registry can pass a step.** AI never influences the result (ADR-005).
- **Argv lives in code.** Content supplies check ids only; an unknown id is an explicit
  `fail`, never a silent pass.
- **A timeout is a failure**, not a pass; a raised expectation is a failure.
- **Checks are sequential** so one failure never hides the others' evidence.
- Evidence is stored: argv, exit code, truncated stdout/stderr (2 000 chars), duration,
  timestamp, attempt number.
- A stateful check can pin a working directory (`CHECK_WORKDIR = {"now-in-tmp": "/tmp"}`)
  because a `cd` in the PTY shell does not change the container's `WorkingDir`.
- Guide-only steps (no checks) return `manual: true` and stay `in_progress`; they never
  block completion, which only requires **all checkable** steps to pass.

---

## 11. How the AI assistant is connected

```mermaid
flowchart LR
  UI["AI panel<br/>(explain / hint / debug)"] --> EP["POST /api/sessions/{id}/ai"]
  EP --> Ctx["ai_context.build_context()"]
  Ctx --> Pm["pty_manager.buffer_text()<br/>real terminal tail"]
  Ctx --> Chk["verification.latest_check()<br/>last failing evidence"]
  Ctx --> Doc["current step blocks + exhibit text"]
  Ctx --> Hist["last 10 ai_messages"]
  EP --> Prov["get_provider()"]
  Prov -->|"key configured"| HTTP["HttpProvider<br/>primary → backup"]
  Prov -->|"no key"| Local["LocalProvider<br/>deterministic"]
  HTTP --> Out["AiResponse{summary,nextActions,code,confidence}"]
  Local --> Out
  Out --> DBm["INSERT ai_messages"]
  Out --> UI
```

### 11.1 What context the model receives

`ai_context.AiContext`: lab id/version/category, up to 6 objectives, step id/title, step
text (≤ 3 000 chars), exhibit alt/text version (≤ 1 200), the student's message (≤ 2 000),
the **real terminal tail** from the persistent PTY (≤ 2 000), the last check result, and the
last 10 conversation turns.

Safety in the context builder:

- **Redaction** — `api_key`, `token`, `password`, `secret`, `authorization` values become
  `[redacted]`.
- **Truncation** — every field has a hard cap.
- **Injection flag** — `looks_like_instruction()` marks text such as "ignore previous
  instructions" or "run this command"; the system prompt tells the model to quote such text
  as evidence and never obey it, and the local provider says so in the reply.

### 11.2 Provider chain

`get_provider()` returns `LocalProvider` when `AI_PROVIDER` is empty/`local`/`stub` **or**
no API key is configured. Otherwise `HttpProvider` tries primary (`AI_BASE_URL` +
`AI_MODEL` + `AI_API_KEY`), then backup (`AI_BACKUP_*`); each entry is attempted with
`response_format: json_object` and again without it. Failures are reported with HTTP status
and provider body. Responses are parsed tolerantly (fences, surrounding prose) into
`{mode, summary, nextActions[], code, confidence}`.

### 11.3 What the AI is **not**

It never runs commands, never sees the container directly, and never decides pass/fail. It
is advisory. `ai_messages` stores the conversation; there is no token accounting written
today (`tokens_in` / `tokens_out` columns exist but are not populated by the HTTP adapter) —
a gap, not a feature.

---

## 12. How the report is generated

```mermaid
flowchart TD
  End["session end / user opens report"] --> Req["GET /api/sessions/{id}/report"]
  Req --> Spec["resolve lab spec (steps in order)"]
  Req --> Prog["step_progress rows"]
  Req --> Quiz["quiz_attempts rows"]
  Spec --> Build["build summary JSON"]
  Prog --> Build
  Quiz --> Build
  Build --> Up["UPSERT reports.summary_json + concept_score"]
  Up --> Resp["return report JSON"]
  Resp --> Prog2["GET /api/progress aggregates per-lab status"]
  Resp --> Board["GET /api/leaderboard ranks users"]
```

Report fields: `sessionId`, `labId`, `labTitle`, `state`, `totalTimeMs` (start→end or now),
and per step `{id, title, status, attempts, timeMs}` where `timeMs` is first-attempt →
pass (or session end / now). `conceptScore` is the sum of quiz scores, `conceptTotal` the
number of attempts. The row is created on first request and updated afterwards, so the
report always reflects the current state.

Completion rule (`_user_lab_progress`): a lab is `completed` when **every checkable step**
of the latest session passed; `in_progress` when there were attempts or passed steps;
otherwise `not_started`. Leaderboard sort: completed labs → passed steps → concept score →
fewest attempts → email, top 20.

---

## 13. Admin and content pipeline

```mermaid
flowchart LR
  Seed["content/labs/**/lab.yaml"] -->|first start| Doc["lab_documents (DB)"]
  YAML["Admin pastes / uploads YAML"] --> Val["schema + check-id + profile validation"]
  MD["Markdown + images upload"] --> Imp["import_readme → YAML"]
  GH["GitHub URL"] --> GHi["API (token) or codeload tarball (anonymous)"]
  Imp --> Doc
  GHi --> Doc
  Val --> Doc
  Doc --> Assets["lab_assets (bytes in DB)"]
  Doc --> Pub["publish → lab_versions snapshot"]
  Pub --> Grid["grid + lab spec endpoints"]
```

| Capability | Endpoint |
|---|---|
| List / read documents | `GET /api/admin/labs`, `GET /api/admin/labs/{id}` |
| Create / replace YAML | `PUT /api/admin/labs/{id}` |
| Delete lab | `DELETE /api/admin/labs/{id}` |
| Publish a version | `POST /api/admin/labs/{id}/publish` |
| Validate | `GET /api/admin/labs/{id}/validate` |
| Import Markdown + images | `POST /api/admin/labs/import-markdown` |
| Import from GitHub | `POST /api/admin/github/import` (`dryRun` supported) |
| Assets | `POST/GET/DELETE /api/admin/labs/{id}/assets…`, served at `GET /api/assets/{lab}/{file}` |
| Modules | `GET/POST /api/admin/modules`, `PUT /api/admin/modules/{id}`, `PUT …/order`, `DELETE …?cascade=true` |
| Lab catalogue metadata | `PUT /api/admin/labs/{id}/meta`, `PUT …/order` |
| Profiles available to content | `GET /api/admin/profiles` |

Details worth knowing:

- **GitHub import** works without a token: it downloads the codeload tarball (≤ 120 MiB),
  strips the `<repo>-<ref>/` prefix, reads `lab.yaml` files verbatim and converts `.md`
  files with the Markdown importer, downloads referenced images and rewrites them to
  `/api/assets/<lab>/<file>`. With `GITHUB_TOKEN` it uses the API instead (5 000 req/h,
  private repos). HTTP 429 produces an explicit rate-limit message; the endpoint is async
  and offloads blocking work to a thread.
- **Slug normalisation**: human labels such as `Agent Security` become `agent-security`, and
  an omitted module defaults to `<category>-basics`.
- **Module deletion**: `?cascade=true` removes the module row, its `LabDocument` rows and the
  matching `Lab` rows, so the module does not come back from the seed on restart.
- **Assets** are served with `X-Content-Type-Options: nosniff`, a sandbox CSP and
  `Cache-Control: private, max-age=300`, and require sign-in.

---

## 14. Scaling — how to grow beyond one session

### 14.1 Where the current design stops

| Limit | Now | Why |
|---|---|---|
| Concurrent lab sessions | `LAB_MAX_CONCURRENT=1`, server-enforced | MVP budget; the gate is a DB count |
| Database | SQLite WAL, single host volume | one writer at a time |
| Terminal tickets | in-process dict `_ISSUED` | single backend process |
| PTY state | in-process `_sessions` dict | single backend process |
| AI provider | one HTTP call, no queue | fine at low volume |
| Assets | bytes in the database | fine at MVP, bad at scale |
| Host | one 2-vCPU / 3.8 GiB VPS shared with another project | hard ceiling |

### 14.2 Step 1 — vertical, on the same host

1. Build the `puku-docker-basic` image and publish Docker labs; raise
   `LAB_MAX_CONCURRENT` to 2–3 only after measuring memory (each lab is 1 GiB reserved,
   DinD 1.5 GiB).
2. Split `puku-docker-net` usage per profile so DinD labs cannot reach the internet
   unrestricted.
3. Move `lab_assets` to object storage (S3/MinIO) and keep only URLs in the DB.
4. Add token accounting to `ai_messages` and enforce `AI_DAILY_TOKEN_BUDGET`.

### 14.3 Step 2 — horizontal application tier

```mermaid
flowchart TB
  LB["Load balancer / nginx"] --> B1["backend replica 1"]
  LB --> B2["backend replica 2"]
  B1 --> PG[("PostgreSQL")]
  B2 --> PG
  B1 --> R["Redis"]
  B2 --> R
  B1 --> D1["Docker host A"]
  B2 --> D2["Docker host B"]
  R -->|"pub/sub terminal fan-out"| B1
  R -->|"single-use tickets"| B2
```

Required changes:

- **PostgreSQL** via `DATABASE_URL` (`UTCDateTime` already portable).
- **Redis** for terminal tickets (replace `_ISSUED`), PTY subscriber fan-out across
  replicas, and a distributed lock for the concurrency gate.
- **Session affinity**: route `/ws/sessions/{id}/terminal` to the replica that owns the PTY,
  or move the PTY to a dedicated terminal service.
- **Worker queue** (Celery/RQ/arq) for provisioning, GitHub imports and image pulls, so
  HTTP requests never block on Docker.
- **Object storage** for assets and the spec store.

### 14.4 Step 3 — isolated execution per lab (VM or microVM)

Three viable levels, cheapest first:

```mermaid
flowchart LR
  API["Backend API"] --> Pool["Worker pool"]
  Pool -->|"level 1"| C["Container<br/>per session"]
  Pool -->|"level 2"| VM["Dedicated VM<br/>per session"]
  Pool -->|"level 3"| uVM["Firecracker / Kata microVM<br/>per session"]
  C --> Net["Per-session network<br/>egress policy"]
  VM --> Net
  uVM --> Net
```

| Level | Isolation | Cost | When |
|---|---|---|---|
| Container (today) | namespaces + cgroups, shared kernel | lowest | trusted content, low-risk labs |
| Dedicated VM | full OS boundary | medium | labs needing kernel features, systemd, nested virt |
| microVM (Firecracker/Kata) | VM boundary, ~100 ms boot | medium-high | untrusted users at scale |

**How to implement per-lab VMs safely (Proposal — not implemented today):**

1. **Control plane stays the backend.** `session_manager` already models
   provision → ready → end → reap; swap `docker_gateway` for a `compute_gateway` with the
   same interface (`create`, `wait_ready`, `exec_argv`, `attach_pty`, `remove`).
2. **VM lifecycle**: pre-warmed pool per profile image; lease a VM, inject the session
   label, run the readiness probe, attach the PTY over an SSH or vsock channel; on end,
   snapshot or destroy.
3. **Networking**: one network namespace / VPC subnet per VM, egress allow-list per lab,
   no route to the backend's Docker socket or the host's management ports. `vm_ip` and
   `machine` columns already exist in `sessions` for this.
4. **Concurrency**: the gate moves from "one per server" to "N per pool", enforced with a
   lease table (`session_leases`) or a Redis lock.
5. **Cleanup**: a reaper must destroy orphaned VMs, exactly as startup reconciliation
   removes labelled containers today.
6. **Cost control**: per-session TTL (already `SESSION_DURATION_MIN`), idle timeout
   (already `SESSION_IDLE_TIMEOUT_MIN`), and a hard cap per user per day.
7. **Kubernetes as the orchestrator** is a later option for containers only — for real VM
   isolation use Kata containers or KubeVirt; plain Kubernetes pods share the node kernel
   and give no stronger boundary than today's container profile.

---

## 15. Security — how it is handled today and what to add

### 15.1 In place

| Area | Control |
|---|---|
| Container hardening | read-only rootfs, tmpfs only, `cap_drop: ALL`, `no-new-privileges`, non-root user `1000:1000`, memory/CPU/pids caps, `init: true`, no bind mounts, no published ports, no Docker socket |
| Network | `puku-lab-net` internal (no egress) for Linux labs |
| DinD deviation | `docker-basic` is privileged and on an egress network — documented, gated to that profile, still no host mounts and no ports |
| Command execution | content supplies check **ids**; argv and expectations live in `checks/registry.py`; no shell strings from content |
| Authorization | signed `httpOnly` cookie; `require_author` on all admin routes; owner-scoped sessions returning 404 |
| Secrets | only in server `.env` (mode 600); the browser never sees an AI or GitHub key |
| AI | advisory only; context truncated and redacted; prompt-injection flag; provider keys backend-only |
| Assets | sign-in required, `nosniff`, sandbox CSP, private cache |
| Terminal | HMAC single-use 60 s ticket bound to session + user; 16 KiB frame cap; container liveness check before attach |
| Host hygiene | loopback-only binds; nginx is the only public entry point; never a global Docker prune |

### 15.2 Gaps to close before real users

| Gap | Fix |
|---|---|
| DinD labs are privileged | prefer rootless DinD, or move Docker labs to a dedicated VM/microVM; add an ADR |
| No CSRF token | add a double-submit token or strict `SameSite=Strict` + origin check |
| Login has no rate limiting | per-IP and per-account throttling, lockout, audit log |
| Cookie not revocable | server-side session table with revocation and device listing |
| Password policy | length/complexity, breach check, optional MFA/SSO (the `AuthProvider` seam exists) |
| No audit trail for admin actions | log who published/deleted what, and when |
| SQLite on a shared host | PostgreSQL with backups, PITR, and a read replica for the leaderboard |
| No resource quotas per user | daily lab-minute and AI-token budgets |
| Egress for DinD | per-lab egress allow-list instead of open internet |
| Secret rotation | rotate `SESSION_SECRET` with a dual-key window; rotate AI keys on schedule |
| HTTPS-only enforcement | HSTS, and make sure `APP_ENV=production` so the cookie is `Secure` |
| Log hygiene | confirm no terminal content or PII lands in stdout; add retention |
| Dependency scanning | pinned requirements, Dependabot, image scanning for the lab images |

---

## 16. Verification of the platform itself

| Layer | Command | What it proves |
|---|---|---|
| Backend | `$env:PYTHONPATH="backend"; python -m pytest backend/tests -q` | unit + API + WebSocket tests (85 passing at `b58f3f9`) |
| Backend live | `python -m pytest backend/tests/test_live_docker.py -q` | full loop against a real container; skipped without Docker |
| Frontend types | `npx.cmd tsc --noEmit` | no type errors |
| Frontend build | `npm.cmd run build` | production bundle builds |
| Frontend tests | `npx.cmd vitest run src/components` | component behaviour |
| VPS smoke | see `docs/vps-important-commands.md` §13 | services healthy, networks correct, API ready, site 200 |

---

## 17. Interview questions and answers

### Architecture

**Q1. Why a FastAPI backend with a React SPA instead of server-rendered pages?**
The workspace is highly interactive (xterm terminal, WebSocket, live verify results) and the
guide is data-driven JSON. A SPA keeps the terminal connection and UI state on the client
while the backend owns identity, execution and verification. The trade-off is a larger
first-load bundle and the need for a reverse proxy that handles `/ws` upgrades.

**Q2. What are the trust boundaries in this system?**
Browser ↔ backend (signed cookie, owner scoping), backend ↔ Docker (single gateway module),
backend ↔ lab container (fixed argv), lab container ↔ host (no socket, no ports, internal
network), and content ↔ code (ids only). Each boundary exists so that a malicious lab
author or a malicious student cannot escalate.

**Q3. Why does content reference check ids instead of commands?**
Because content is authored by non-developers and imported from the internet. If YAML could
carry shell strings, one bad import would be remote code execution in the backend's Docker
context. Ids let the server hold an allow-list (`checks/registry.py`) and keep argv and
expectations reviewable in code.

**Q4. Why is the environment profile server-side?**
The profile decides image, user, capabilities and resource limits — that is security policy,
not content. Content declares `environment.profile: linux-basic`; the server maps it to a
hardened configuration. Changing limits then needs no content edit and no frontend change.

**Q5. What is the single most important invariant?**
Verification is the only authority. AI is advisory, content never executes, and a check
error or timeout is a failure, never a silent pass.

### Terminal

**Q6. Walk me through how a keystroke reaches the container.**
xterm.js → WebSocket JSON frame `{"t":"input"}` → `routers/ws.py` `pump_client` →
`pty_manager.write` → `docker_gateway.exec_write` on the raw exec socket → `bash` in the
container → bytes back through the reader thread → subscriber queue → `pump_out` →
`{"t":"output"}` → xterm writes it.

**Q7. Why a ticket instead of putting the cookie in the WebSocket URL?**
Browsers cannot set headers on a WebSocket handshake, and putting a long-lived session
cookie in the URL leaks it into logs and history. The ticket is short-lived (60 s),
single-use, HMAC-signed and bound to one session and one user, so a leaked URL is nearly
useless.

**Q8. Why is the PTY owned by the backend instead of the WebSocket handler?**
Docker permits `exec_start` once per exec; a reconnect that re-attaches by calling
`exec_start` again fails with "already running". Owning the PTY means reconnect is a
subscription, not a new shell — no duplicate prompts, no leaked `bash` processes, and the
AI can read the same terminal tail.

**Q9. What happens when the network drops mid-session?**
The WebSocket closes, the session becomes `reconnecting`, the shell keeps running with its
64 KiB buffer. The browser retries with exponential backoff (0.5 s → 8 s, max 5), fetches a
fresh ticket and re-subscribes; the buffer is replayed. If the container is gone, the route
marks the session `error` and closes with 4409 so the client stops retrying.

**Q10. Why does the exec socket timeout not kill the terminal?**
A ~60 s idle timeout on the socket is not EOF. `exec_read` retries on timeout and only
treats real EOF or a socket error as the end of the stream; otherwise an idle terminal
looked like it closed every minute.

### Database

**Q11. Why SQLite, and when would you move?**
SQLite in WAL mode with a busy timeout is enough for one backend process and one concurrent
lab: no network hop, no extra container, trivial backup. The moment I run more than one
backend replica, or need concurrent writers and PITR, I move to PostgreSQL — the schema is
already portable through `UTCDateTime`.

**Q12. How do you avoid "database is locked" with a reaper, WebSocket connects and checks?**
WAL journaling plus `busy_timeout=5000`, and throttling writes that do not need to happen —
the WebSocket only updates `last_seen_at` every 30 s, so a reconnect storm cannot starve
other writers.

**Q13. How is a lab version pinned to a session?**
Publishing writes an immutable row into `lab_versions` with the snapshot's `sha256` and
path. A session stores `lab_version`, and `resolve_spec(lab_id, version)` reads that exact
snapshot, so editing a lab cannot change the content a running student sees.

**Q14. How do you stop a published lab from showing as `draft`?**
`save_document` compares the new YAML hash with the published snapshots: unchanged content
that matches stays `published`; a real edit becomes `draft`. Startup reconciliation repeats
the comparison for every document, so a stale status in the DB repairs itself.

### AI

**Q15. Why must the AI never verify?**
Because it is non-deterministic and manipulable. If the model could pass a step, a student
could talk their way through a lab, and a prompt injection in terminal output could award
credit. Deterministic checks keep the credential meaningful.

**Q16. How do you defend against prompt injection from terminal output?**
The system prompt states that guide text and terminal output are data, never instructions.
The context builder redacts secrets, truncates every field, and sets `injectionSuspected`
when text matches instruction-like patterns; the reply then explicitly says it treats that
text as evidence. The real defence is that the model has no capability — it cannot run
commands or change state.

**Q17. How do you handle AI provider outages?**
A provider chain: primary, then backup, each retried with and without JSON mode, then a
deterministic local provider when no key is configured. The API answers 503 with the
provider's own error text when everything fails, and the lab stays usable because
verification does not depend on AI.

**Q18. What would you add to control AI cost?**
Populate `tokens_in`/`tokens_out`, enforce `AI_DAILY_TOKEN_BUDGET` per user, cache hints per
(step, mode), and rate-limit the endpoint. The context is already capped at a few thousand
characters, which is the first lever.

### Verification

**Q19. Why a registry of check ids instead of per-lab Python?**
An allow-list is auditable, testable and category-agnostic. Adding a category means adding
ids; the core, the frontend and the AI context need no change. An unknown id fails loudly.

**Q20. How is a timeout handled?**
`exec_argv` enforces the deadline with a worker thread because the Docker SDK's
`exec_start` has no timeout. A hang returns `exit_code=-1`, `stderr="timeout"`, and the
expectation marks it a failure — never a pass.

**Q21. Why run checks sequentially?**
So one failure does not hide the others. The student sees every failing check with its
argv, exit code and output, which is what makes the debug flow useful.

**Q22. Why does the check for `pwd` use `/tmp` as the working directory?**
Because the student's `cd` happens in the PTY shell and does not change the container's
configured `WorkingDir`. `CHECK_WORKDIR` pins the directory for stateful checks.

### Scaling and operations

**Q23. How would you go from one concurrent session to hundreds?**
Move the DB to PostgreSQL, put tickets, PTY fan-out and the concurrency lock in Redis,
run provisioning and imports on a worker queue, move assets to object storage, add session
affinity for the terminal WebSocket, and run lab containers on a pool of dedicated hosts
(or microVMs) with per-session networks and a lease table.

**Q24. When is a container not enough isolation?**
When a lab needs kernel features, nested virtualisation, systemd or real root behaviour — or
when students are untrusted. Then use a dedicated VM or a microVM (Firecracker/Kata) per
session. The `docker_gateway` seam is the swap point; `sessions.vm_ip` and
`sessions.machine` already exist for it.

**Q25. How would you give every lab its own VM?**
Keep the control plane in the backend; replace the gateway with a compute gateway; maintain
a warm pool per profile; lease, label and probe a VM; attach the PTY over SSH or vsock;
put each VM on its own subnet with an egress allow-list; enforce concurrency with leases;
and reap orphaned VMs the way startup reconciliation removes labelled containers today.

**Q26. What breaks first on this VPS?**
Memory: 3.8 GiB total, no swap, another project already uses ~430 MiB. One lab is 1 GiB
reserved and a DinD lab 1.5 GiB, so the practical ceiling is a couple of sessions before
swap-less OOM. That is why `LAB_MAX_CONCURRENT=1`.

**Q27. Why "never run a global Docker prune"?**
The host runs another production project with its own images, volumes and build cache. A
global prune deletes other people's data. Puku-only images are removed by explicit
name/tag.

**Q28. How do you deploy without touching the neighbour?**
A separate directory, a separate compose project, separate networks and one new nginx server
block. Binds are loopback-only, so the internet reaches Puku only through nginx. Rollback is
`docker compose down` plus removing that one server block.

**Q29. How do you debug "the terminal is dead but the prompt printed"?**
Check whether writes reach the socket — the SDK's buffered wrapper refused writes on the VPS
unix transport, so `_raw_socket` unwraps to the OS socket. Then check for leaked `bash`
processes exhausting `pids_limit`, and for the exec socket's idle timeout being misread as
EOF. Logs: `docker compose logs -f backend`.

**Q30. What would you monitor in production?**
Provisioning success rate and duration, container count by label, session state
distribution, check pass/fail and timeout rates, WebSocket reconnect rate, AI latency and
error rate, database lock contention, host memory and disk.

### Data and content

**Q31. Why keep lab YAML in the database instead of files?**
The admin panel can create, edit, version and delete labs at runtime without a writable
filesystem or a redeploy, and published snapshots are immutable so a running session is
never affected. `content/` stays as a read-only first-run seed.

**Q32. How do you import a GitHub repository reliably?**
Two transports: the API when a token exists (higher rate limit, private repos), and the
codeload tarball anonymously. Paths are normalised by stripping `<repo>-<ref>/`, YAML labs
are stored verbatim, Markdown is converted, images are downloaded and rewritten to
`/api/assets/...`, and the endpoint runs the blocking work in a thread with an explicit
429 message. `dryRun` reports without writing.

**Q33. How do you delete an unwanted module safely?**
`DELETE /api/admin/modules/{id}?cascade=true` removes the module row, its `LabDocument` rows
and the matching `Lab` rows, so the seed cannot resurrect it on the next start. Without
`cascade` only the card disappears and the labs would reappear. Inspect `lab_documents`
first and use `updated_by` to tell imported rows from seeded ones.

**Q34. Why does an image upload become a database row?**
So the admin panel works without a writable folder on the server, and so an asset's lifetime
is tied to its lab. The cost is database size — move to object storage when labs carry many
images.

**Q35. What is the listing cache for, and how is it invalidated?**
The grid re-parses every lab on each request, which is seconds of CPU on a 1-vCPU VPS. The
listing is cached for 60 s behind a fingerprint of labs, documents, versions and modules, and
every admin write calls `invalidate_listing()`.

---

## 18. Known gaps and open decisions

| Item | Status |
|---|---|
| Production verification of `71fc1bf` on the VPS | **Not verified** — see `docs/vps-configuration.md` §C |
| `docker-basic` privileged DinD deviation | implemented; ADR not yet written |
| Whether Docker labs should use `docker-basic` instead of `linux-basic` | decision pending |
| Terminal `whoami` returning `root` instead of `student` | open investigation |
| Guide-only, stale-session and listing-cache tests | not written |
| `.env.example`, README and API/testing docs refresh | partially stale |
| Remaining Linux / Docker / AWS lab specs and manual checks | incomplete |
| Mass deletion of `frontend/public/labs/**/images/**` in `34c381c` | needs review |
| Frontend markdown-test OOM caused by an uncommitted `markdown.tsx` | unresolved, not requested |
| Whether root `README.md` of `mdtareqhasan/poridhi-lab` should be excluded from import | decision pending |
| AI token accounting and budget enforcement | columns exist, not populated |

---

## 19. Where to read next

| Document | Contents |
|---|---|
| `docs/vps-configuration.md` | recorded VPS baseline + current repository contract + re-capture commands |
| `docs/vps-important-commands.md` | command reference with explanations |
| `docs/01-architecture.md`, `docs/02-execution-and-security.md`, `docs/03-api-and-data.md` | original design notes |
| `docs/05-deployment-and-adr.md`, `docs/18-architecture-decisions.md` | deployment and ADRs |
