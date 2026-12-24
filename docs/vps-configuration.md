# VPS configuration snapshot — kubijatra.com

Captured from the operator's terminal output (`docker ps`, `docker stats --no-stream`, `docker system df`,
`docker network ls`, `ls /etc/nginx/sites-enabled/`, `ufw status`, `free -h`, `df -h`).
This is the **pre-deployment baseline** for Puku Interactive Learning Hub, taken after the Fuel project was
removed (see §9). Re-run the same commands after deployment and diff against this file
(plan §12.1 / Phase 7 "existing services untouched").

> Scope note: this file records the *host* state only. Puku adds `/opt/puku-labs`, its own Compose
> project `puku-labs`, its own internal network `puku-net`, and one new nginx server block
> `labs.kubijatra.com`. Nothing below may be edited, restarted, or re-bound.

## 1. Host

| Property | Value |
|---|---|
| Host name | `kubijatra` (root shell) |
| Memory | 3.8 GiB total, 1.2 GiB used, 2.6 GiB available |
| Swap | 0 B (none configured — do **not** add silently, plan §12.3) |
| Disk (`/dev/vda1`) | 48 GB total, 16 GB used, 33 GB available |
| CPU | 2 vCPU (plan §12.3 budget assumption) |
| Firewall | UFW: OpenSSH, Nginx Full allowed (v4 + v6) |

## 2. Running containers (baseline — 2, both pre-existing)

| Name | Image | Status | Published ports |
|---|---|---|---|
| cou-bus-tracker-app | cou-bus-tracker-app | Up 6 weeks (healthy) | none |
| cou-bus-tracker-postgres | postgres:17-alpine | Up 6 weeks (healthy) | 127.0.0.1:5432 -> 5432/tcp |

Resource limits in use: `cou-bus-tracker-app` 1.5 GiB, `cou-bus-tracker-postgres` 1 GiB.
Both are **untouched** by the Fuel cleanup and must stay healthy across Puku deployment.

## 3. Container resource usage at capture time

| Name | CPU % | Memory | PIDs |
|---|---|---|---|
| cou-bus-tracker-app | 0.16 | 399 MiB | 36 |
| cou-bus-tracker-postgres | 0.84 | 31.45 MiB | 8 |

## 4. Storage baseline

The `docker system df` numbers above were taken **before** the Fuel removal and are stale; re-measure
with `docker system df` and compare against §9.

| Type | Total | Active | Size | Reclaimable |
|---|---|---|---|---|
| Images | (re-measure) | — | — | — |
| Containers | 2 | 2 | — | 0 B |
| Local volumes | (re-measure) | — | — | — |
| Build cache | (re-measure) | — | — | — |

**Never run a global prune on this host** — `docker system prune`, `docker builder prune`,
`docker image prune -a`, `docker volume prune` would remove other projects' images, volumes and the
Cou Bus Tracker data (plan §12.3). Only remove Puku-owned images by explicit name/tag.

## 5. Docker networks (baseline — 4)

| Name | Driver | Scope |
|---|---|---|
| backend_default | bridge | local |
| bridge | bridge | local |
| host | host | local |
| none | null | local |

`puku-net` does not exist yet. Create it **internal** so lab containers get no outbound egress:

```
docker network create --internal puku-net
```

Then `docker network inspect puku-net --format '{{.Internal}}'` must print `true`.
`docker-compose.yml` already declares `puku-net: external: true`, and `LAB_NETWORK=puku-net` in `.env`
is what the `linux-basic` profile attaches lab containers to (`backend/app/services/profiles.py`).

## 6. Nginx sites enabled (baseline)

```
kubijatra.com.conf   -> /etc/nginx/sites-available/kubijatra.com.conf
```

The three Fuel demo server blocks (`fuel-demo.kubijatra.com`, `grafana-demo.kubijatra.com`,
`prometheus-demo.kubijatra.com`) were removed together with the Fuel containers — see §9.
`labs.kubijatra.com` is **not** configured yet.

## 7. Ports

**Claimed by existing services (do not reuse):**

| Port | Owner |
|---|---|
| 80 / 443 | nginx |
| 5432 | cou-bus-tracker-postgres |

**Freed by the Fuel removal — available again** (Puku does not need them, but they no longer conflict):
15173, 18080, 18000, 13000, 19090, 15432.

**Claimed by Puku** (already written into `docker-compose.yml`):

| Port | Service |
|---|---|
| 127.0.0.1:15174 | frontend container |
| 127.0.0.1:18081 | backend (FastAPI) |

Lab containers publish **no** ports (plan §12.2).

## 8. Deployment checklist derived from this baseline

1. `docker network create --internal puku-net` → `docker network inspect puku-net` shows
   `"Internal": true`. This network is owned solely by Puku.
2. Clone the repo to `/opt/puku-labs`:

   ```
   mkdir -p /opt/puku-labs && cd /opt/puku-labs
   git clone https://github.com/mdtareqhasan/Poridhi-Intreactive-Lab.git .
   ```

   Then create `.env` (`chmod 600`, git-ignored) with a random
   `SESSION_SECRET` (the cookie-signing secret read at `backend/app/config.py:14` — **not**
   `SECRET_KEY`), `LAB_NETWORK=puku-net`, `LAB_IMAGE=puku-linux-basic:dev`; keep `DEMO_AUTO_LOGIN`
   empty on the VPS. Add the bootstrap admin account too: `ADMIN_EMAIL` + `ADMIN_PASSWORD` — the
   backend creates that user with role `admin` on first start (leave `ADMIN_EMAIL` empty to skip).
3. `docker build -t puku-linux-basic:dev -f spikes/Dockerfile.linux-basic spikes` — the tag must
   equal `LAB_IMAGE` (default `puku-linux-basic:dev`, read at `backend/app/config.py:26` and used by
   the `linux-basic` profile); verify with `docker images | grep puku`.
4. `docker compose -f docker-compose.yml up -d --build` from `/opt/puku-labs`; **no** other project
   or existing container is restarted, and **no** global prune is run at any point.
5. Add `deploy/nginx/labs.kubijatra.com.conf` as a new file in `sites-available`, link it in
   `sites-enabled`, `nginx -t`, `systemctl reload nginx`. Do **not** edit `kubijatra.com.conf`.
6. `certbot --nginx -d labs.kubijatra.com` (new cert only; existing certs untouched).
7. Record after-deploy state:
   - `docker ps --format '{{.Names}} {{.Status}}'` → `cou-bus-tracker-app` and
     `cou-bus-tracker-postgres` still healthy, plus `puku-frontend` and `puku-backend`.
   - `docker ps --filter label=puku.session` → empty when no student session is running.
   - `docker network inspect puku-net --format '{{.Internal}}'` → `true`.
   - `curl -s http://127.0.0.1:18081/healthz` → `{"status":"ok"}`.
   - `curl -s -o /dev/null -w '%{http_code}' https://labs.kubijatra.com/` → 200 (after certbot).
8. Rollback: `docker compose down` in `/opt/puku-labs`, remove the `labs.kubijatra.com` symlink and
   its cert; the two Cou Bus Tracker containers are never touched by that.

## 9. Change log

| Change | Detail |
|---|---|
| Fuel project removed | The six Fuel containers (`fuel-grafana`, `fuel-prometheus`, `fuel-frontend`, `fuel-backend`, `fuel-postgres`, `fuel-simulator-api`), its `fuel-platform_fuel-net` network, and its three nginx server blocks (`fuel-demo`, `grafana-demo`, `prometheus-demo`) were deleted by the operator. Ports freed: 15173, 18080, 18000, 13000, 19090, 15432. Baseline re-captured: memory available 2.0 → 2.6 GiB, disk 33 GB available on `/dev/vda1`. `cou-bus-tracker-app` and `cou-bus-tracker-postgres` left untouched and healthy. |
