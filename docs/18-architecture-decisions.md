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
