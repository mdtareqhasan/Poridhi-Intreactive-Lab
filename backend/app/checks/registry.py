"""Check registry — the ONLY place lab-container exec happens (§20.4).

Content references a check **id**; the argv and expectation for that id live here.
Adding a category's check pack means registering more ids — no core change (§0B.3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ..services import docker_gateway as docker

TIMEOUT_SECONDS = 10
EVIDENCE_LIMIT = 2000


@dataclass
class CheckSpec:
    argv: list[str]
    expect: Callable[[docker.ExecResult], tuple[bool, str]]
    title: str = ""


@dataclass
class CheckOutcome:
    check_id: str
    status: str  # pass | fail
    evidence: dict
    reason: str = ""


REGISTRY: dict[str, CheckSpec] = {
    # --- MVP pack: Linux beginner lab (§9.1) ---
    "now-in-tmp": CheckSpec(
        argv=["pwd"],
        expect=lambda r: (r.exit_code == 0 and r.stdout.strip() == "/tmp", "pwd output"),
        title="current directory is /tmp",
    ),
    "hello-file-exists": CheckSpec(
        argv=["test", "-f", "/home/student/hello.txt"],
        expect=lambda r: (r.exit_code == 0, "file exists"),
        title="hello.txt exists",
    ),
    "hello-file-content": CheckSpec(
        argv=["grep", "-q", "^hello$", "/home/student/hello.txt"],
        expect=lambda r: (r.exit_code == 0, "file contains hello"),
        title="hello.txt contains hello",
    ),
    "listing-shows-file": CheckSpec(
        argv=["ls", "/home/student"],
        expect=lambda r: ("hello.txt" in r.stdout, "ls output"),
        title="home listing shows hello.txt",
    ),
    "hello-file-mode": CheckSpec(
        argv=["stat", "-c", "%a", "/home/student/hello.txt"],
        expect=lambda r: (r.stdout.strip() == "644", "file mode"),
        title="hello.txt mode is 644",
    ),
    # --- Kubernetes pack (post-MVP lab, §5.4/§9.1): registered now so the Pod lab content
    # validates and its checks return deterministic evidence; with no approved `k8s-*`
    # profile yet, kubectl is absent and every check fails honestly (never faked). ---
    "pod-running": CheckSpec(
        argv=["kubectl", "get", "pod", "my-nginx", "-o", "jsonpath={.status.phase}"],
        expect=lambda r: (r.exit_code == 0 and r.stdout.strip() == "Running", "phase"),
        title="my-nginx Pod phase is Running",
    ),
    "pod-ready": CheckSpec(
        argv=["kubectl", "get", "pod", "my-nginx", "-o", "jsonpath={.status.containerStatuses[0].ready}"],
        expect=lambda r: (r.stdout.strip() == "true", "ready"),
        title="my-nginx container is ready",
    ),
    "pod-image": CheckSpec(
        argv=["kubectl", "get", "pod", "my-nginx", "-o", "jsonpath={.spec.containers[0].image}"],
        expect=lambda r: (r.stdout.strip().startswith("nginx:"), "image"),
        title="my-nginx runs an nginx image",
    ),
    "exec-nginx-version": CheckSpec(
        argv=["kubectl", "exec", "my-nginx", "--", "nginx", "-v"],
        expect=lambda r: ("nginx version:" in (r.stderr + r.stdout), "nginx -v"),
        title="nginx -v answers inside the Pod",
    ),
    "cluster-nodes-ready": CheckSpec(
        argv=["kubectl", "get", "nodes", "--no-headers"],
        expect=lambda r: (
            r.exit_code == 0
            and any("Ready" in ln for ln in r.stdout.splitlines())
            and all("Ready" in ln for ln in r.stdout.splitlines() if ln.strip()),
            "nodes",
        ),
        title="all cluster nodes are Ready",
    ),
}


def known(check_id: str) -> bool:
    return check_id in REGISTRY


def run_check(container_ref: str, check_id: str) -> CheckOutcome:
    spec = REGISTRY.get(check_id)
    if spec is None:
        return CheckOutcome(
            check_id=check_id,
            status="fail",
            evidence={"argv": [], "exitCode": -1, "stdoutTruncated": "", "durationMs": 0},
            reason="unknown check id",
        )
    # A stateful check (one whose answer depends on the shell's current directory) runs in
    # the directory that check is about; every other check is relative to the profile's
    # working directory. The argv itself always comes from this registry, never from content.
    workdir = docker.CHECK_WORKDIR.get(check_id)
    result = docker.exec_argv(
        container_ref, list(spec.argv), timeout=TIMEOUT_SECONDS, workdir=workdir
    )
    try:
        passed, reason = spec.expect(result)
    except Exception as exc:  # a check error is FAIL, never a silent pass (Diagram 13)
        passed, reason = False, f"check raised: {exc}"
    return CheckOutcome(
        check_id=check_id,
        status="pass" if passed else "fail",
        evidence={
            "argv": result.argv,
            "exitCode": result.exit_code,
            "stdoutTruncated": result.stdout[:EVIDENCE_LIMIT],
            "stderrTruncated": result.stderr[:EVIDENCE_LIMIT],
            "durationMs": result.duration_ms,
            "ts": None,
        },
        reason=reason,
    )


def run_checks(container_ref: str, check_ids: list[str]) -> list[CheckOutcome]:
    """Sequential; returns every result so one failing check never hides other evidence."""
    return [run_check(container_ref, check_id) for check_id in check_ids]
