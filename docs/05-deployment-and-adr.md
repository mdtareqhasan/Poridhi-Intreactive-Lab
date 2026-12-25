# 05 · Deployment, ops and open questions

## Isolation contract (§12.1)

New directory `/opt/puku-labs/`, own Compose project `puku-labs`, own networks `puku-net`,
`puku-lab-net` and `puku-docker-net`. No edits to existing containers, networks, ports or nginx
blocks — the only addition is one new nginx server block for `labs.kubijatra.com`. Rollback =
remove the compose project and that block.

Created once, before the first `up`:

```
docker network create puku-net                              # egress: frontend <-> backend
docker network create --internal puku-lab-net               # no egress: linux-basic labs
docker network create puku-docker-net                       # egress: docker-basic (DinD) labs
docker network inspect puku-lab-net --format '{{.Internal}}'  # must print true
```

The internal flag belongs on **`puku-lab-net`**, the network `linux-basic` lab containers join
(`LAB_NETWORK=puku-lab-net`) — that is what gives them no outbound egress (§9.2).
`docker-compose.yml` declares `puku-net` and `puku-lab-net` as `external: true`. `puku-net` must
stay non-internal: the backend lives on it and needs outbound access for GitHub archive imports
and AI provider calls, so making it internal would silently break both.

## Ports (§12.2)

| Service | Bind |
|---|---|
| Frontend | `127.0.0.1:15174` |
| Backend | `127.0.0.1:18081` |
| Database | SQLite file in the `puku-data` volume |
| Lab containers | no published ports (internal `puku-lab-net` only) |

## Resource budget (§12.3)

Frontend ≤ 64 MiB · backend ≤ 384 MiB · lab container ≤ 1 GiB RAM / 0.5 CPU / 256 pids ·
1 concurrent session enforced in the session manager · log rotation 10 MB × 3 · prune only puku-owned
profile images, never globally. No swap added silently.

## Files

- `docker-compose.yml` — frontend + backend only; lab containers are created at runtime.
- `deploy/nginx/labs.kubijatra.com.conf` — `/api/` and `/ws/` to `:18081`, `/` to `:15174`.
- `.env.example` — names only; real values live on the server with `chmod 600`.

## Ops (§12.4)

Compose `pull/build && up -d` in `/opt/puku-labs` only. Nightly `sqlite3 .backup`, weekly spec-store
tarball. Structured logs to stdout. Healthchecks on both containers (`/healthz`, `/readyz`).

**Never run a global Docker prune on the VPS** — `docker system prune`, `docker builder prune`,
`docker image prune -a`, `docker volume prune` remove images, volumes and build cache belonging to
other projects on this host. Prune only Puku-owned profile images, by explicit name/tag.

Server-side `.env` (`chmod 600`) keys that matter: `SESSION_SECRET` (cookie-signing secret, random —
the name is `SESSION_SECRET`, not `SECRET_KEY`), `LAB_NETWORK=puku-lab-net`, `LAB_IMAGE=puku-linux-basic:dev`,
`AI_PROVIDER=local`, and `DEMO_AUTO_LOGIN` left empty on the VPS.

`ADMIN_EMAIL` + `ADMIN_PASSWORD` seed one `admin` user on first start (empty = skip). Lab content
lives in the **database** (`lab_documents` / `lab_versions`): the admin panel at `/admin` uploads a
`lab.yaml`, validates it against the schema, and publishes an immutable version, so the VPS needs no
writable `content/` directory. `content/labs/**` on disk is only the first-run seed and never
overwrites a document edited in the panel.

Host state before deploying (containers, networks, ports, disk, RAM, change log) is recorded in
`docs/vps-configuration.md` — re-run those commands after deploy and diff.

## Open questions (§18) — owner answers needed

1. Is `labs.kubijatra.com` confirmed, with TLS from the existing Certbot flow?
2. Docker and Kubernetes profiles each need their own feasibility gate ADR before any lab using them
   can be published.
3. Real Poridhi SSO contract (post-MVP).
4. AI provider and budget — verify current terms at build time.
5. Font licences (Inter Tight, TX-02) and supply of the official Poridhi logo assets.
6. Puku editor MVP depth — currently a file viewer over the session's files.
7. Image pipeline for post-MVP profiles (registry, pull budget on a 26 GB disk).
8. **Production accent:** the tokens use periwinkle `#B0B3FC`; the Puku screenshots use a violet
   gradient for buttons and active tabs. Until answered, tokens stay periwinkle and violet appears only
   where the S7 anatomy is copied.

## ADRs

- **ADR-001** `linux-basic` on the shared host — accepted, numbers in `docs/18-architecture-decisions.md`
- **ADR-002** Vite SPA replicating a Next.js reference design
- **ADR-003** SQLite → PostgreSQL portability (`UTCDateTime` keeps aware UTC on both)
- **ADR-004** exhibits as React primitives + data, posters as fallback
- **ADR-005** verification is deterministic, AI advisory only
- **ADR-006** production accent (open, §18.8)
- **ADR-007** technology-independent core + Linux-first MVP; Docker/Kubernetes profiles gated post-MVP
