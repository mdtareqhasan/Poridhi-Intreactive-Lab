"""Phase 0 feasibility spike — §7.4 MVP profile `linux-basic`.

Measures on this machine: container boot time (x3), a representative beginner
command sequence, and peak memory. Writes spikes/adr-001-measurements.json.

Usage:  python spikes/phase0_spike.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

NETWORK = "puku-net"
IMAGE = "puku-linux-basic:dev"
DOCKERFILE = Path(__file__).with_name("Dockerfile.linux-basic")
LABELS = ["--label", "puku.spike=phase0"]

RUN_SEQUENCE = [
    ["pwd"],
    ["cd", "/tmp"],
    ["pwd"],
    ["mkdir", "-p", "/home/student/demo"],
    ["touch", "/home/student/hello.txt"],
    ["ls", "-l", "/home/student"],
    ["stat", "-c", "%a", "/home/student/hello.txt"],
]


def sh(argv: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(argv, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise SystemExit(f"command failed: {' '.join(argv)}\n{proc.stderr}")
    return proc


def build_image() -> float:
    start = time.perf_counter()
    sh(["docker", "build", "-t", IMAGE, "-f", str(DOCKERFILE), str(DOCKERFILE.parent)])
    return round(time.perf_counter() - start, 2)


def run_once(label: str) -> dict:
    started = time.perf_counter()
    sh([
        "docker", "run", "-d", "--name", label,
        "--network", NETWORK,
        "--user", "1000:1000",
        # §7.3 read-only rootfs + a writable tmpfs from the student home upward; only the
        # session's own workspace volume is host-backed (§7.3 "no host bind-mounts except workspace").
        # §7.3 read-only rootfs + writable tmpfs; Docker mounts tmpfs root-owned (0755), so the
        # student's home needs an explicit mode. Only the session's own workspace is persistent.
        "--read-only", "--tmpfs", "/home/student:rw,size=32m,mode=1777",
        "--tmpfs", "/tmp:rw,size=64m", "--tmpfs", "/run:rw,size=16m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--memory", "1g", "--cpus", "0.5", "--pids-limit", "256",
        "--init", "--log-opt", "max-size=10m",
        "--label", "puku.session=spike", "--label", "puku.user=spike",
        IMAGE, "sleep", "600",
    ])
    created = time.perf_counter()

    # readiness: shell responsive
    deadline = created + 180
    while time.perf_counter() < deadline:
        probe = sh(["docker", "exec", label, "/bin/sh", "-c", "echo ready"], check=False)
        if probe.returncode == 0 and "ready" in probe.stdout:
            break
        time.sleep(0.05)
    ready = time.perf_counter()

    seq_start = time.perf_counter()
    for argv in RUN_SEQUENCE:
        r = sh(["docker", "exec", "-w", "/home/student", label, *argv], check=False)
        if argv == ["cd", "/tmp"]:
            continue
        if r.returncode != 0:
            raise SystemExit(f"spike command failed: {argv} -> {r.stderr.strip()}")
    seq_ms = round((time.perf_counter() - seq_start) * 1000)

    stats = sh(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", label]).stdout.strip()
    inspect = sh(["docker", "inspect", label, "--format"] + [
        "{{.HostConfig.Memory}}|{{.HostConfig.NanoCpus}}|{{.HostConfig.PidsLimit}}"
        "|{{.HostConfig.ReadonlyRootfs}}|{{json .HostConfig.CapDrop}}"
        "|{{json .HostConfig.SecurityOpt}}|{{json .Config.User}}"
    ]).stdout.strip()
    sh(["docker", "rm", "-f", label], check=False)

    return {
        "label": label,
        "boot_ms": round((ready - started) * 1000),
        "create_ms": round((created - started) * 1000),
        "command_sequence_ms": seq_ms,
        "mem_usage": stats,
        "hardening": inspect.split("|"),
    }


def main() -> int:
    print("building", IMAGE)
    build_seconds = build_image()
    runs = [run_once(f"puku-spike-{i}") for i in (1, 2, 3)]
    out = {
        "image": IMAGE,
        "network": NETWORK,
        "build_seconds": build_seconds,
        "runs": runs,
        "note": "boot_ms = docker run start -> shell responsive; see docs/18-architecture-decisions.md ADR-001",
    }
    dest = Path(__file__).with_name("adr-001-measurements.json")
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
