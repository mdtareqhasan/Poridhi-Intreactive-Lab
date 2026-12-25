# VPS configuration — kubijatra.com / labs.kubijatra.com

Two parts:

- **§A — Recorded baseline** (captured earlier from operator terminal output: `docker ps`,
  `docker stats --no-stream`, `docker system df`, `docker network ls`,
  `ls /etc/nginx/sites-enabled/`, `ufw status`, `free -h`, `df -h`). Values in this part are
  historical and must be re-measured.
- **§B — Current repository contract** (what `docker-compose.yml`, `deploy/nginx/`,
  `backend/app/config.py` and the profiles require today). This part is verified against the
  code in this repository.

Live host values are **not** re-verified in this document. §C lists the exact commands to
re-capture them.

> Scope: Puku owns `/opt/puku-labs`, the compose project `puku-labs`, the networks
> `puku-net` + `puku-docker-net`, and one nginx server block `labs.kubijatra.com`.
> Nothing else on the host may be edited, restarted or re-bound.

---

## A. Recorded baseline (historical — re-measure before relying on it)

### A1. Host

| Property | Value at capture |
|---|---|
| Host name | `kubijatra` (root shell) |
| Memory | 3.8 GiB total, 1.2 GiB used, 2.6 GiB available |
| Swap | 0 B — do **not** add silently |
| Disk (`/dev/vda1`) | 48 GB total, 16 GB used, 33 GB available |
| CPU | 2 vCPU |
| Firewall | UFW: OpenSSH, Nginx Full allowed (v4 + v6) |

### A2. Pre-existing containers (must stay untouched and healthy)

| Name | Image | Status at capture | Published ports |
|---|---|---|---|
| cou-bus-tracker-app | cou-bus-tracker-app | Up 6 weeks (healthy) | none |
| cou-bus-tracker-postgres | postgres:17-alpine | Up 6 weeks (healthy) | 127.0.0.1:5432 → 5432/tcp |

Resource limits in use: app 1.5 GiB, postgres 1 GiB.

### A3. Container usage at capture

| Name | CPU % | Memory | PIDs |
|---|---|---|---|
| cou-bus-tracker-app | 0.16 | 399 MiB | 36 |
| cou-bus-tracker-postgres | 0.84 | 31.45 MiB | 8 |

### A4. Networks at capture

`backend_default`, `bridge`, `host`, `none`. The Puku networks did not exist yet.

### A5. Nginx at capture

`kubijatra.com.conf` only. The three Fuel demo blocks were removed together with the Fuel
containers. `labs.kubijatra.com` was not configured yet.

### A6. Ports

| Port | Owner |
|---|---|
| 80 / 443 | nginx |
| 5432 | cou-bus-tracker-postgres |
| 15173, 18080, 18000, 13000, 19090, 15432 | freed by Fuel removal (unused by Puku) |

**Never run a global prune on this host** — `docker system prune`, `docker builder prune`,
`docker image prune -a`, `docker volume prune` would remove other projects' images, volumes
and the Cou Bus Tracker data. Remove only Puku-owned images by explicit name/tag.

### A7. Change log

| Change | Detail |
|---|---|
| Fuel project removed | Six Fuel containers, the `fuel-platform_fuel-net` network and three nginx server blocks (`fuel-demo`, `grafana-demo`, `prometheus-demo`) were deleted by the operator. Ports freed: 15173, 18080, 18000, 13000, 19090, 15432. Cou Bus Tracker left untouched and healthy. |

---

## B. Current repository contract (verified against code)

### B1. Compose services (`docker-compose.yml`)

| Service | Build | Host bind | Memory | Networks |
|---|---|---|---|---|
| `frontend` | `./frontend` (nginx:alpine serving the built SPA) | `127.0.0.1:15174:80` | 64 m | `puku-net` |
| `backend` | `./backend` (FastAPI/uvicorn on `:8000`) | `127.0.0.1:18081:8000` | 384 m | `puku-net`, `puku-lab-net` |

Backend volumes:

| Mount | Purpose |
|---|---|
| `puku-data:/data` | SQLite DB `sqlite:////data/puku.db`, WAL files and `SPEC_STORE=/data/spec-store`. Persists across rebuilds. |
| `./content:/content:ro` | First-run seed only, read-only. `CONTENT_ROOT=/content`. |
| `/var/run/docker.sock:/var/run/docker.sock` | The backend is the **only** component that reaches Docker. Lab containers never get the socket. |

Backend healthcheck: `python -c "urllib.request.urlopen('http://localhost:8000/healthz')"`,
interval 30 s, timeout 5 s, 3 retries.

`backend/app/main.py` exposes `/healthz` (`{"status":"ok"}`) and `/readyz`
(`{"status":"ready","database":"ok"}`, runs `SELECT 1`).

### B2. Networks

| Network | Driver | Internal | Used by |
|---|---|---|---|
| `puku-net` | bridge | false (verified 2026-12-25) | `frontend` ↔ `backend` only. The backend needs egress here for GitHub imports and AI provider calls. |
| `puku-lab-net` | bridge | **true** (verified 2026-12-25) | `linux-basic` lab containers (`LAB_NETWORK=puku-lab-net`). This is what denies them outbound egress. |
| `puku-docker-net` | bridge | false (required, verified 2026-12-25) | `docker-basic` (DinD) lab containers only — nested image pulls need egress (`DOCKER_NETWORK`). |

`puku-net` and `puku-lab-net` are declared `external: true` in compose, so they must exist
before `docker compose up`:

```bash
docker network create --driver bridge puku-net
docker network create --driver bridge --internal puku-lab-net
docker network create --driver bridge puku-docker-net
```

The `internal` flag belongs on **`puku-lab-net`**, the network `linux-basic` lab containers
actually join. `puku-net` must stay non-internal: the backend lives on it and needs
outbound access for GitHub archive imports and AI provider calls. Keep the two separate —
making `puku-net` internal would silently break both.

### B3. Lab container profiles (`backend/app/services/profiles.py`)

`linux-basic` (default, `LAB_IMAGE=puku-linux-basic:dev`):

| Setting | Value |
|---|---|
| user | `1000:1000` |
| read-only rootfs | true |
| tmpfs | `/home/student` 32 m mode 1777, `/tmp` 64 m, `/run` 16 m |
| capabilities | drop ALL, `no-new-privileges` |
| memory / cpu / pids | `LAB_MEM_LIMIT_MB` (1024) / `LAB_CPU_LIMIT` (0.5) / `LAB_PIDS_LIMIT` (512) |
| network | `LAB_NETWORK` (`puku-lab-net`, internal → no egress) |
| ports | none (`publish_all_ports: False`) |
| bind mounts | none (`volumes: {}`) |
| init | true; log rotation 10 m × 3 |
| readiness probe | `/bin/sh -c "echo ready"` (up to 180 s) |

`docker-basic` (DinD, `DOCKER_BASIC_IMAGE=puku-docker-basic:dev`) — **documented deviation**:

| Setting | Value |
|---|---|
| user | `0:0` |
| privileged | **true** (the inner daemon needs namespaces) |
| read-only rootfs | false |
| cap_drop / security_opt | none |
| memory / cpu / pids | 1536 m / 1.0 / 1024 |
| network | `DOCKER_NETWORK` (`puku-docker-net`, egress) |
| DNS | `1.1.1.1`, `8.8.8.8` (the embedded resolver fails for nested pulls) |
| ports / host mounts | none |
| readiness probe | `docker info >/dev/null 2>&1 && echo ready` |
| Activate Server argv | `/usr/local/bin/puku-activate-server` |

Every lab container is labelled `puku.session`, `puku.user`, `puku.profile`.

### B4. Session policy (`backend/app/config.py`, `services/session_manager.py`)

| Setting | Env | Default |
|---|---|---|
| Concurrent lab sessions | `LAB_MAX_CONCURRENT` | `1` (server-enforced, 409 otherwise) |
| Session duration | `SESSION_DURATION_MIN` | 60 |
| Idle timeout | `SESSION_IDLE_TIMEOUT_MIN` | 15 |
| Stale-release grace | `SESSION_STALE_GRACE_MIN` | 10 |
| Reaper tick | `REAPER_TICK_SECONDS` | 30 |

Startup reconciliation removes labelled containers with no live DB session and marks
`provisioning` rows as `error` when the backend restarted mid-provision.

### B5. Reverse proxy (`deploy/nginx/labs.kubijatra.com.conf`)

| Location | Upstream | Notes |
|---|---|---|
| `/api/` | `http://127.0.0.1:18081` | `proxy_read_timeout 180s` (DinD first start can exceed 60 s) |
| `/ws/` | `http://127.0.0.1:18081` | HTTP/1.1 + `Upgrade`/`Connection`, `proxy_read_timeout 3600s` |
| `/` | `http://127.0.0.1:15174` | SPA |

Logs: `/var/log/nginx/labs.access.log`, `/var/log/nginx/labs.error.log`.
Certbot rewrites this file in place when issuing the certificate. Never edit
`kubijatra.com.conf`.

### B6. Environment (`.env`, mode 600, git-ignored)

Names that matter; values live only on the server:

| Name | Purpose |
|---|---|
| `APP_ENV` | `production` enables the `Secure` cookie flag |
| `DATABASE_URL` | compose overrides to `sqlite:////data/puku.db` |
| `SPEC_STORE` | compose overrides to `/data/spec-store` |
| `CONTENT_ROOT` | compose overrides to `/content` |
| `SESSION_SECRET` | HMAC key for the session cookie **and** terminal tickets. Not `SECRET_KEY`. |
| `LAB_NETWORK`, `DOCKER_NETWORK` | `puku-lab-net` (internal), `puku-docker-net` (egress) |
| `LAB_IMAGE`, `DOCKER_BASIC_IMAGE` | must match the built image tags |
| `LAB_MEM_LIMIT_MB`, `LAB_CPU_LIMIT`, `LAB_PIDS_LIMIT` | lab container caps |
| `LAB_MAX_CONCURRENT`, `SESSION_*`, `REAPER_TICK_SECONDS` | session policy |
| `AI_PROVIDER`, `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` | primary AI provider (OpenAI-compatible) |
| `AI_BACKUP_API_KEY`, `AI_BACKUP_BASE_URL`, `AI_BACKUP_MODEL` | backup provider, tried on primary failure |
| `AI_DAILY_TOKEN_BUDGET` | budget guard |
| `GITHUB_TOKEN` | optional; raises GitHub import rate limits and enables private repos |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | bootstrap admin, created once on first start |
| `DEMO_AUTO_LOGIN` | leave **empty** in production |
| `DEMO_SEED_ACCOUNTS` | `1` on the demo deployment seeds `lab123@gmail.com` / `admin123@gmail.com` |

### B7. Content and admin

Lab content lives in the database (`lab_documents`, `lab_versions`, `lab_assets`,
`lab_modules`); `content/labs/**` is only the first-run seed and never overwrites a document
edited in the admin panel. The admin panel at `/admin` supports YAML upload/edit, Markdown
and GitHub import (anonymous or token), asset upload, module create/edit/reorder/delete
(`?cascade=true` removes the module's labs), lab reorder, and publish (immutable version
snapshot). Startup reconciliation repairs a document's `status` from the published snapshot
hashes, so a lab whose current YAML matches a published snapshot stays `published`.

---

## C. Re-capture the live host state (run on the VPS, paste results back)

```bash
cd /opt/puku-labs && echo "== git ==" && git log --oneline -3 && git status --short && echo "== containers ==" && docker ps --format '{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' && echo "== lab containers ==" && docker ps -a --filter label=puku.session --format '{{.Names}}\t{{.Status}}' && echo "== stats ==" && docker stats --no-stream --format '{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.PIDs}}' && echo "== networks ==" && docker network ls && docker network inspect puku-net --format 'puku-net internal={{.Internal}}' && docker network inspect puku-lab-net --format 'puku-lab-net internal={{.Internal}}' && docker network inspect puku-docker-net --format 'puku-docker-net internal={{.Internal}}' && echo "== images ==" && docker images | grep puku && echo "== nginx ==" && ls -l /etc/nginx/sites-enabled/ && nginx -t 2>&1 && echo "== ufw ==" && ufw status && echo "== host ==" && free -h && df -h / && nproc && echo "== api ==" && curl -s http://127.0.0.1:18081/healthz && echo && curl -s http://127.0.0.1:18081/readyz && echo && echo "== site ==" && curl -s -o /dev/null -w 'https %{http_code}\n' https://labs.kubijatra.com/
```

Database snapshot (read-only):

```bash
cd /opt/puku-labs && docker compose exec backend python - <<'PY'
import sqlite3
con = sqlite3.connect("/data/puku.db"); con.row_factory = sqlite3.Row
print("-- modules --")
for r in con.execute("select id,title,category,order_hint from lab_modules order by order_hint,id"): print(dict(r))
print("-- labs per module --")
for r in con.execute("select module,count(*) n from labs group by module order by module"): print(dict(r))
print("-- document status --")
for r in con.execute("select status,count(*) n from lab_documents group by status"): print(dict(r))
print("-- imported rows (updated_by not null) --")
for r in con.execute("select id,status,updated_by from lab_documents where updated_by is not null"): print(dict(r))
print("-- live sessions --")
for r in con.execute("select id,user_id,lab_id,state from sessions where state not in ('ended','expired','error')"): print(dict(r))
PY
```

## D. Deployment checklist

1. Create the three networks if missing; verify `Internal` flags (§B2).
2. `cd /opt/puku-labs && git pull origin main`.
3. Build lab images if their Dockerfiles changed; tags must equal `.env`.
4. `docker compose up -d --build backend` (add `frontend` for UI changes).
5. `docker compose ps` — backend healthy; Cou Bus Tracker containers still healthy.
6. `docker ps --filter label=puku.session` — empty when no student is active.
7. `curl -s http://127.0.0.1:18081/readyz` — database ok.
8. `curl -s -o /dev/null -w '%{http_code}' https://labs.kubijatra.com/` — 200.
9. `nginx -t` before any nginx reload; only `labs.kubijatra.com.conf` is ever touched.

Rollback: `docker compose down` in `/opt/puku-labs`, remove the `labs.kubijatra.com`
symlink and its cert. The Cou Bus Tracker containers are never touched by that.

---

## Related documents

- `docs/vps-important-commands.md` — command reference with explanations.
- `docs/system-design-and-interview-guide.md` — full system design, workflows, scaling, security, Q&A.
- `docs/05-deployment-and-adr.md` — deployment steps and ADRs.
