# 18 · Architecture Decision Records

Append-only. Never rewrite history — supersede with a new ADR.

## ADR-001 · MVP lab-machine profile `linux-basic` on the shared host

- **Status:** accepted (Phase 0 gate, §7.4)
- **Date:** recorded during Phase 0 implementation
- **Context:** the VPS budget is ~2 vCPU / 3.8 GiB total with ~2 GiB free and 26 GB disk, shared with
  pre-existing services. §0B.5 makes one beginner Linux lab the MVP demo/E2E lab, so only the `linux-basic`
  profile needs a feasibility gate now. Docker/Kubernetes profiles stay post-MVP behind their own gates.
- **Measured (local equivalent host, 12 vCPU / 7.4 GiB reported, Linux-container Docker):**

  | Run | create (ms) | boot → shell responsive (ms) | 7-command beginner sequence (ms) | memory |
  |---|---|---|---|---|
  | 1 | 690 | 929 | 1694 | 1.0 MiB / 1 GiB |
  | 2 | 709 | 979 | 1697 | 0.9 MiB / 1 GiB |
  | 3 | 715 | 941 | 1595 | 0.9 MiB / 1 GiB |

  Raw numbers: `spikes/adr-001-measurements.json`. Image build from `spikes/Dockerfile.linux-basic`: 1.95 s
  (cached layers).
- **Hardening actually verified with `docker inspect` (not assumed):** `ReadonlyRootfs=true`,
  `CapDrop=["ALL"]`, `SecurityOpt=["no-new-privileges"]`, `User="1000:1000"`,
  `Memory=1073741824`, `NanoCpus=500000000`, `PidsLimit=256`, `--init`, `--log-opt max-size=10m`,
  network `puku-net`, no published ports, no host bind-mount, no `docker.sock`.
- **Deviation recorded (§7.3):** the read-only rootfs plus a writable `tmpfs` at `/home/student`
  (`mode=1777`) is the profile's workspace, because the student user must create files in its home and
  Docker mounts tmpfs root-owned. No host path is bind-mounted. The persistent-per-session workspace
  volume remains an option for later profiles.
- **Decision:** `linux-basic` is **approved**. Boot is ~1 s, peak memory ~1 MiB — three orders of magnitude
  inside the ≤1.2 GiB p95 budget, with 1 concurrent session (§12.3). No swap was added.
- **Consequences:** Phase 4 may implement the profile as specified. `puku-net` was created as an internal
  bridge network so lab containers cannot reach host services (§9.3). Any future profile needs its own ADR
  with its own numbers; a failed gate leaves that profile unavailable without changing core contracts.

## ADR-002 · `docker-basic` profile: privileged Docker-in-Docker for the simple Docker labs

- **Status:** accepted for the demo deployment (2026-12-24), documented deviation from §7.3.
- **Context:** the kept Docker labs (Basic Docker Concepts ×5 + Docker Compose ×2) need real
  `docker`/`docker compose` commands inside the lab terminal. The only approved profile was
  `linux-basic` (no Docker), so every Docker command failed with "command not found".
  Mounting the host `docker.sock` into student containers was rejected outright (§9.3:
  host-root equivalent). Docker-in-Docker is the remaining option and requires a
  privileged lab container — accepted here only for this one profile, only for these labs,
  still 1 concurrent session, no host bind-mounts, no published ports.
- **Measured (local Docker Desktop host):** image `puku-docker-basic:dev` (587 MB, from
  `docker:27-dind` + bash/curl/git/vim, compose plugin included in the base image);
  inner dockerd starts with vfs storage; `docker --version` (27.5.1) and
  `docker compose version` (v2.33.0) pass; nested `docker run --rm nginx:alpine nginx -v`
  passes with the image preloaded. Limits raised for this profile only: 1536 MiB RAM,
  1.0 CPU, 1024 pids (plan §12.3 caps apply to `linux-basic`).
- **Known limitation:** nested image pulls need working DNS inside DinD — the entrypoint
  writes public resolvers (1.1.1.1/8.8.8.8) into `/etc/resolv.conf` and the gateway passes
  them as container DNS, because the embedded 127.0.0.11 resolver misbehaves from inside
  nested Docker. On Docker Desktop the nested pull still fails (Desktop's VM networking
  blocks direct resolver traffic); on native Linux (the VPS) the same setup is the standard
  DinD pattern and pulls directly. Verify on the VPS with
  `docker run --rm nginx:alpine echo ok` before relying on it.
- **Risk accepted:** a privileged lab container can attack the host kernel/userspace far
  more easily than `linux-basic`. This is demo-grade isolation, not production sandboxing
  (§9.3): before any public/multi-student launch, Docker labs need VM-grade isolation
  (per-student VMs or a sandbox provider) or this profile must be disabled —
  `approved=false` in `profiles.py` turns it off without touching content or core code.
