# 02 · Execution environment and security

## Model

One restricted container per session, created by the backend from the **server-side** environment
profile the lab declares. The container is disposable: session end or expiry stops and removes it.

## Profiles (§7.2)

| Profile | Contents | Status |
|---|---|---|
| `linux-basic` | Ubuntu 22.04 + bash/coreutils/grep/sed/procps/vim-tiny, non-root `student` user | ✅ approved (ADR-001) |
| `docker-*` | Docker-in-Docker or equivalent | ⏸ post-MVP, own gate |
| `k8s-*` | single-node kind/k3s inside the container | ⏸ post-MVP, own gate |

A profile carries image, display label, user, resource limits, network policy, tmpfs map and readiness
probe. Publish validation rejects a lab whose profile is unknown or unapproved.

## Hardening baseline (§7.3) — verified with `docker inspect`

`ReadonlyRootfs=true`, `CapDrop=["ALL"]`, `SecurityOpt=["no-new-privileges"]`, `User="1000:1000"`,
`Memory=1 GiB`, `NanoCpus=0.5`, `PidsLimit=256`, `--init`, log caps 10 MB × 3, network `puku-net`
(internal), no published ports, no host bind-mounts, no docker socket inside the lab container.

**Recorded deviation:** Docker mounts tmpfs root-owned, so the student's home is a writable tmpfs with
`mode=1777`. The root filesystem stays read-only and no host path is bind-mounted (ADR-001).

## Verification registry (§9.1)

`command_exit0`, `output_contains`, `output_matches_regex`, `file_exists`, `file_contains`,
`file_mode_equals`, `jsonpath_equals`, `process_running`, `port_listening` are the generic shapes; the
MVP registers five concrete ids for the Linux lab:

| Check id | argv | pass |
|---|---|---|
| `now-in-tmp` | `pwd` (run in `/tmp`) | output `/tmp` |
| `hello-file-exists` | `test -f /home/student/hello.txt` | exit 0 |
| `hello-file-content` | `grep -q ^hello$ /home/student/hello.txt` | exit 0 |
| `listing-shows-file` | `ls /home/student` | contains `hello.txt` |
| `hello-file-mode` | `stat -c %a /home/student/hello.txt` | `644` |

Rules: argv is built in code and never from content; 10 s timeout; stdout/stderr truncated to 2000
chars in evidence; a check error is FAIL; `run_checks` runs sequentially and returns every result.

`CHECK_WORKDIR` pins a stateful check to the directory it is about (`now-in-tmp` → `/tmp`), because a
`cd` typed in the PTY does not change the container's configured working directory.

## Terminal WebSocket (§6.4)

`POST /api/sessions/{id}/terminal-ticket` mints an HMAC ticket valid 60 s and single-use. The client
connects to `/ws/sessions/{id}/terminal?ticket=…`; frames are JSON (`input`, `resize`, `output`, `state`,
`error`), max 16 KB each, output chunked at 8 KB. The server enforces owner + session state. On
disconnect the session moves to `reconnecting`; the PTY lives in the container, so a fresh ticket
re-attaches.

## Threat model (§9.2)

| Risk | Control |
|---|---|
| command injection | fixed argv from the registry, no shell interpolation from content |
| container escape | hardening baseline, no docker socket, gateway-only Docker access |
| host filesystem access | read-only rootfs, no host bind-mounts |
| unauthorised WS | ticketed, single-use, owner-checked, short-lived |
| cross-user session access | every query filtered by `user_id`, foreign ids → 404 |
| path traversal | lab ids slug-validated, spec store paths resolved inside its root |
| resource exhaustion | per-container caps, 1 concurrent session, reaper for expiry and idle |
| prompt injection | terminal text and lab text are data; flagged, quoted, never obeyed |
| secret exposure | redaction in the context builder; keys backend-only |
| malicious lab content | schema + registry validation; publish requires the author role |

Container isolation here is **prototype-grade** (shared host kernel). The production path is a
per-student VM or sandbox provider.
