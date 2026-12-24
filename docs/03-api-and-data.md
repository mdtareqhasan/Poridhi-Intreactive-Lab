# 03 · API and data

## Database

SQLite (WAL) in the MVP, PostgreSQL later via `DATABASE_URL`. Session is the hub table.

| Table | Key columns |
|---|---|
| `users` | `id`, `email`, `password_hash`, `role`, `created_at` |
| `labs` | `id`, `slug`, `title`, `category`, `module`, `level`, `duration_min`, `order_hint` |
| `lab_versions` | `lab_id`, `version`, `spec_path`, `sha256`, `published_at`, `published_by` |
| `sessions` | `user_id`, `lab_id`, `lab_version`, `state`, `container_ref`, `machine`, `vm_ip`, `ends_at`, timestamps |
| `step_progress` | `session_id`, `step_id`, `status`, `attempts`, `started_at`, `passed_at` |
| `check_results` | `session_id`, `step_id`, `check_id`, `status`, `evidence_json`, `attempt` |
| `ai_messages` | `session_id`, `mode`, `role`, `content_json` |
| `quiz_attempts` | `session_id`, `block_id`, `answers_json`, `score` |
| `reports` | `session_id`, `summary_json`, `concept_score` |

Datetimes are stored and read as aware UTC via the `UTCDateTime` type decorator — SQLite has no
timezone, so the decorator normalises on both sides and the same code keeps working on PostgreSQL.

## Endpoints

| Method · path | Auth | Purpose |
|---|---|---|
| `POST /api/auth/register` · `login` · `logout` · `GET /api/auth/me` | public/session | demo auth, httpOnly signed cookie |
| `GET /api/lab-groups` · `/api/lab-groups/{group}/{module}` | student | grid data |
| `GET /api/labs/{labId}` · `/api/labs/{labId}/spec?version=` | student | details + versioned spec |
| `POST /api/sessions` `{labId}` | student | activate (201; idempotent per live lab+user) |
| `GET /api/sessions/{id}` | owner | state, timer, step progress |
| `POST /api/sessions/{id}/terminal-ticket` | owner | 60 s single-use WS ticket |
| `POST /api/sessions/{id}/checks` `{stepId}` | owner | run the step's checks → evidence |
| `POST /api/sessions/{id}/ai` `{mode,message,stepId}` | owner | Explain / Hint / Debug |
| `POST /api/sessions/{id}/quiz` `{blockId,answers}` | owner | concept check |
| `POST /api/sessions/{id}/end` | owner | end session, remove container |
| `GET /api/sessions/{id}/report` | owner | lab report |
| `POST /api/admin/labs/{labId}/publish` `{version}` | author | immutable version (validated) |
| `GET /api/admin/labs/{labId}/validate` | student | CI gate without publishing |
| `GET /api/content/schema` | student | exported JSON Schema of the spec |
| `GET /healthz` · `GET /readyz` | public | probes |

Errors: `401` unauthenticated · `403` role missing · `404` not found or not owned · `409` wrong state
or concurrency · `422` schema · `503` AI provider down.

## Session lifecycle

`requested → provisioning → running ⇄ reconnecting → checking → passed|failed → ending → ended`
plus `error` when provisioning fails twice. The concurrency rule is server-side: one live session
overall in the MVP, `409` otherwise. A lab the same user already has live is reused instead.

## AI (§8)

`AIProvider.complete(ctx, mode)` is provider-independent. The MVP ships a deterministic local provider
so the whole loop works with no key; `AI_PROVIDER=http` + `AI_BASE_URL`/`AI_MODEL`/`AI_API_KEY` selects
the HTTP adapter. The context builder sends only abstract fields — lab id/version/category, objectives,
step blocks, exhibit textVersion, the student message, a redacted terminal excerpt, the last check
evidence and ≤10 history turns — and flags text that reads like an instruction so it is quoted as
evidence rather than obeyed. Response shape: `{mode, summary, nextActions[], code, confidence}`.
