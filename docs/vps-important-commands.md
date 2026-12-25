# VPS important commands — Puku Interactive Learning Hub

Cheat-sheet for operating the production VPS (`labs.kubijatra.com`, project directory
`/opt/puku-labs`). Every command is **read-only or Puku-scoped** unless the section says
otherwise. Nothing here touches the Cou Bus Tracker containers, the
`kubijatra.com.conf` nginx site, or the host firewall.

> Golden rules
> 1. Never run a global prune (`docker system prune`, `docker image prune -a`,
>    `docker volume prune`, `docker builder prune`). Other projects share this host.
> 2. Never restart nginx with a failing config — always `nginx -t` first.
> 3. Take a DB backup before any destructive content change (see §7).

---

## 1. Connect and orient

| Command | What it does |
|---|---|
| `ssh root@<vps-ip>` | Open a root shell on the VPS. |
| `cd /opt/puku-labs` | Enter the Puku project directory (git checkout + `.env` + compose file). |
| `pwd && ls -la` | Confirm you are in the right directory and see `docker-compose.yml`, `.env`. |
| `git status` | Show local modifications (a clean tree is expected in production). |
| `git log --oneline -10` | Last 10 commits — compare with `origin/main` before deploying. |
| `git rev-parse HEAD` | Current deployed commit SHA. |

## 2. Deploy / update

```bash
cd /opt/puku-labs && git pull origin main && docker compose up -d --build backend && docker compose ps
```

| Part | Meaning |
|---|---|
| `cd /opt/puku-labs` | Run everything inside the Puku project directory. |
| `git pull origin main` | Fetch + fast-forward to the latest `main` (the branch all work is pushed to). |
| `docker compose up -d --build backend` | Rebuild the backend image from `./backend`, recreate **only** the backend container, start it detached. The frontend is untouched. |
| `docker compose ps` | Show Puku services and their health/state. |

Frontend (UI) changes need both services rebuilt:

```bash
cd /opt/puku-labs && git pull origin main && docker compose up -d --build backend frontend && docker compose ps
```

Lab-image changes (the containers students actually shell into):

```bash
cd /opt/puku-labs && docker build -t puku-linux-basic:dev -f spikes/Dockerfile.linux-basic spikes
cd /opt/puku-labs && docker build -t puku-docker-basic:dev -f spikes/Dockerfile.docker-basic spikes
```

The tag **must** equal `LAB_IMAGE` / `DOCKER_BASIC_IMAGE` in `.env`.

## 3. Service status and health

| Command | What it does |
|---|---|
| `docker compose ps` | Puku services only (`frontend`, `backend`) + health. |
| `docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'` | Every running container on the host, incl. the untouched Cou Bus Tracker ones. |
| `docker ps --filter label=puku.session` | Student lab containers. **Empty when no session is active.** |
| `docker ps -a --filter label=puku.session` | Lab containers including stopped ones (should be empty; leftovers mean a failed cleanup). |
| `curl -s http://127.0.0.1:18081/healthz` | Backend liveness — expect `{"status":"ok"}`. |
| `curl -s http://127.0.0.1:18081/readyz` | Backend + database readiness — expect `{"status":"ready","database":"ok"}`. |
| `curl -s -o /dev/null -w '%{http_code}' https://labs.kubijatra.com/` | Public site check — expect `200`. |
| `docker stats --no-stream` | One-shot CPU/RAM snapshot of all containers. |

## 4. Logs (debugging)

| Command | What it does |
|---|---|
| `docker compose logs --tail=200 backend` | Last 200 backend log lines (session provisioning, checks, AI, errors). |
| `docker compose logs -f backend` | Follow backend logs live (Ctrl+C to stop). |
| `docker compose logs --tail=100 frontend` | nginx-in-frontend logs (static bundle + proxy errors). |
| `docker logs <lab-container> --tail=100` | Logs of one student lab container. |
| `tail -n 100 /var/log/nginx/labs.error.log` | Reverse-proxy errors for `labs.kubijatra.com`. |
| `tail -n 100 /var/log/nginx/labs.access.log` | Public request log. |
| `journalctl -u nginx -n 100 --no-pager` | nginx service log. |

## 5. Docker networks and images

| Command | What it does |
|---|---|
| `docker network ls` | All networks. Expect `puku-net` (egress, backend only), `puku-lab-net` (internal, Linux labs) and `puku-docker-net` (egress, DinD labs). |
| `docker network inspect puku-lab-net --format '{{.Internal}}'` | Must print `true` — Linux lab containers get no outbound internet. |
| `docker network inspect puku-net --format '{{.Internal}}'` | Expected `false` — the backend needs egress for GitHub imports and AI calls. |
| `docker network inspect puku-docker-net --format '{{.Internal}}'` | Expected `false` — nested image pulls need egress. |
| `docker images | grep puku` | Puku-owned lab images (`puku-linux-basic:dev`, `puku-docker-basic:dev`). |
| `docker inspect <lab-container> --format '{{json .HostConfig.SecurityOpt}}'` | Confirm `no-new-privileges` on non-DinD labs. |
| `docker inspect <lab-container> --format '{{json .Config.ExposedPorts}}'` | Should be `null` — labs publish no ports. |

Create the networks once (idempotent — ignore "already exists"):

```bash
docker network create --driver bridge puku-net
docker network create --driver bridge --internal puku-lab-net
docker network create --driver bridge puku-docker-net
```

## 6. Database (SQLite inside the `puku-data` volume)

The backend stores everything in `/data/puku.db` inside the `puku-data` named volume.
There is **no host port** for the database; query it through the backend container.

```bash
docker compose exec backend python - <<'PY'
import sqlite3
con = sqlite3.connect("/data/puku.db")
for t in ("users","lab_modules","labs","lab_documents","lab_versions","sessions","step_progress","check_results","ai_messages","quiz_attempts","reports","lab_assets"):
    try:
        print(t, con.execute(f"select count(*) from {t}").fetchone()[0])
    except Exception as e:
        print(t, "ERR", e)
PY
```

| Command | What it does |
|---|---|
| `docker compose exec backend ls -la /data` | See `puku.db`, WAL files and `spec-store`. |
| `docker compose exec backend sqlite3 /data/puku.db ".tables"` | List tables (needs `sqlite3` in the image; otherwise use the Python snippet above). |
| `docker compose exec backend python -c "from app.db import init_db; init_db(); print('ok')"` | Re-create missing tables / add missing columns (safe, non-destructive). |

Useful read-only queries (Python, inside the backend container):

```bash
docker compose exec backend python - <<'PY'
import sqlite3
con = sqlite3.connect("/data/puku.db"); con.row_factory = sqlite3.Row
print("-- modules --")
for r in con.execute("select id,title,category,order_hint from lab_modules order by order_hint,id"):
    print(dict(r))
print("-- labs per module --")
for r in con.execute("select module,count(*) n from labs group by module order by module"):
    print(dict(r))
print("-- documents --")
for r in con.execute("select id,status,sha256,updated_by from lab_documents order by id"):
    print(dict(r))
print("-- live sessions --")
for r in con.execute("select id,user_id,lab_id,state,container_ref from sessions where state not in ('ended','expired','error')"):
    print(dict(r))
PY
```

## 7. Backups and restore

```bash
cd /opt/puku-labs && mkdir -p backups && docker compose exec -T backend cat /data/puku.db > backups/puku-$(date +%F-%H%M).db && ls -la backups
```

Restore (stop backend first — single writer):

```bash
cd /opt/puku-labs && docker compose stop backend && docker compose cp backups/<file>.db backend:/data/puku.db && docker compose start backend && docker compose ps
```

> `puku.db` may have `-wal`/`-shm` sidecars. A copy taken while the backend is writing can be
> inconsistent — stop the backend before a backup you intend to restore.

## 8. Session / container cleanup

| Command | What it does |
|---|---|
| `docker ps -a --filter label=puku.session` | Find orphaned lab containers. |
| `docker rm -f <container>` | Remove one specific orphaned lab container (never use a wildcard). |
| `docker compose restart backend` | Restart the backend; on start it reconciles DB sessions against labelled containers and removes unknown ones. |

`POST /api/sessions/{id}/end` is the normal path; manual `docker rm` is a last resort and the
backend will mark the session `error` on the next read.

## 9. Reverse proxy and TLS

| Command | What it does |
|---|---|
| `nginx -t` | Validate all nginx configs — **must pass before reload**. |
| `systemctl reload nginx` | Apply config without dropping connections. |
| `ls -l /etc/nginx/sites-enabled/` | See which sites are active (expect `kubijatra.com.conf` + `labs.kubijatra.com.conf`). |
| `certbot certificates` | List certificates and expiry for each domain. |
| `certbot renew --dry-run` | Test automatic renewal. |
| `dig +short labs.kubijatra.com` | Confirm DNS still points at this VPS. |

`labs.kubijatra.com` proxies `/api/` and `/ws/` to `127.0.0.1:18081` and `/` to
`127.0.0.1:15174`. Never edit `kubijatra.com.conf` for Puku work.

## 10. Environment and secrets

| Command | What it does |
|---|---|
| `ls -l /opt/puku-labs/.env` | Should be `-rw-------` (mode 600). |
| `grep -v -E 'KEY|SECRET|PASSWORD|TOKEN' /opt/puku-labs/.env` | Show non-secret settings safely. |
| `docker compose config` | Render the effective compose configuration. |
| `docker compose exec backend env | grep -E '^(APP_ENV|DATABASE_URL|CONTENT_ROOT|SPEC_STORE|LAB_|DOCKER_)'` | See what the backend actually received. |

Never paste `SESSION_SECRET`, `AI_API_KEY`, `AI_BACKUP_API_KEY`, `GITHUB_TOKEN` or
`ADMIN_PASSWORD` into chat, tickets or screenshots.

## 11. Host resources

| Command | What it does |
|---|---|
| `free -h` | Memory (this host has ~3.8 GiB, no swap). |
| `df -h /` | Disk usage. |
| `docker system df` | Docker disk usage — **read only**, never followed by a prune. |
| `uptime` | Load average. |
| `ufw status` | Firewall rules (OpenSSH + Nginx Full expected). |

## 12. Emergency rollback

```bash
cd /opt/puku-labs && git log --oneline -5            # pick the last good SHA
cd /opt/puku-labs && git checkout <good-sha> && docker compose up -d --build backend frontend && docker compose ps
cd /opt/puku-labs && git checkout main               # return to the branch afterwards
```

A code rollback does **not** roll back database content. Restore the backup from §7 if the
change also wrote to the DB.

## 13. Full health check (copy-paste)

```bash
cd /opt/puku-labs && echo "== git ==" && git log --oneline -1 && echo "== services ==" && docker compose ps && echo "== lab containers ==" && docker ps --filter label=puku.session && echo "== networks ==" && docker network inspect puku-net --format 'puku-net internal={{.Internal}}' && docker network inspect puku-lab-net --format 'puku-lab-net internal={{.Internal}}' && docker network inspect puku-docker-net --format 'puku-docker-net internal={{.Internal}}' && echo "== api ==" && curl -s http://127.0.0.1:18081/healthz && echo && curl -s http://127.0.0.1:18081/readyz && echo && echo "== site ==" && curl -s -o /dev/null -w 'https %{http_code}\n' https://labs.kubijatra.com/ && echo "== host ==" && free -h && df -h / | tail -1
```

---

## Related documents

- `docs/vps-configuration.md` — the recorded VPS configuration snapshot.
- `docs/system-design-and-interview-guide.md` — architecture, workflows, scaling, security, Q&A.
- `docs/05-deployment-and-adr.md` — deployment steps and architecture decision records.
