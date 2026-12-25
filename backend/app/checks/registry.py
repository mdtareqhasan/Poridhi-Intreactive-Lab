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


# --- generic check factories (fixed argv built here, never from content) -----------
def _file_exists(path: str, title: str) -> CheckSpec:
    return CheckSpec(argv=["test", "-f", path], expect=lambda r: (r.exit_code == 0, "file exists"), title=title)


def _dir_exists(path: str, title: str) -> CheckSpec:
    return CheckSpec(argv=["test", "-d", path], expect=lambda r: (r.exit_code == 0, "directory exists"), title=title)


def _file_contains(path: str, needle: str, title: str) -> CheckSpec:
    return CheckSpec(
        argv=["grep", "-q", "-F", "--", needle, path],
        expect=lambda r: (r.exit_code == 0, "file contains expected text"),
        title=title,
    )


def _mode_equals(path: str, mode: str, title: str) -> CheckSpec:
    want = mode.lstrip("0") or "0"
    return CheckSpec(
        argv=["stat", "-c", "%a", path],
        expect=lambda r: (r.stdout.strip() == want, "file mode"),
        title=title,
    )


def _output_contains(argv: list[str], needle: str, title: str) -> CheckSpec:
    return CheckSpec(
        argv=list(argv),
        expect=lambda r: (needle in (r.stdout + r.stderr), "output contains expected text"),
        title=title,
    )


def _docker_absent(name: str, title: str) -> CheckSpec:
    """Pass when the named container is gone (cleanup steps end with `docker rm`)."""
    return CheckSpec(
        argv=["docker", "ps", "-a", "--format", "{{.Names}}"],
        expect=lambda r: (r.exit_code == 0 and name not in (r.stdout + r.stderr).split(), "container absent"),
        title=title,
    )


def _exit0(argv: list[str], title: str) -> CheckSpec:
    return CheckSpec(argv=list(argv), expect=lambda r: (r.exit_code == 0, "exit 0"), title=title)


def _compose_service_up(service: str, title: str) -> CheckSpec:
    """Pass when a Compose service has a running container.

    Asks the daemon by label instead of running `docker compose ps`, so the answer does
    not depend on which directory the student's shell happens to be in — a `cd` in the
    PTY never changes the container's WorkingDir, and the check has no way to know the
    project directory. Labels are set by Compose on every service container.
    """
    return CheckSpec(
        argv=[
            "docker",
            "ps",
            "--filter",
            f"label=com.docker.compose.service={service}",
            "--format",
            "{{.Names}}",
        ],
        expect=lambda r: (
            r.exit_code == 0 and bool(r.stdout.strip()),
            f"a running container for compose service '{service}'",
        ),
        title=title,
    )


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
    # --- AUTO-WIRED LAB CHECKS BEGIN (scripts/wire_lab_checks.py) ---
    # linux-mastering-linux-file-system-navigation step 3
    "01-linux-mastering-linux-s3-dir1": _dir_exists("/home/student/code/lab/projects/website", "directory website exists"),
    # linux-mastering-linux-file-system-navigation step 3
    "01-linux-mastering-linux-s3-dir2": _dir_exists("/home/student/code/lab/documents/reports", "directory reports exists"),
    # linux-mastering-linux-file-system-navigation step 3
    "01-linux-mastering-linux-s3-dir3": _dir_exists("/home/student/code/lab/documents/notes", "directory notes exists"),
    # linux-user-and-group-management step 3
    "02-linux-user-and-group--s3-user1": _output_contains(["id", "nabil"], "(nabil)", "user nabil exists"),
    # linux-user-and-group-management step 3
    "02-linux-user-and-group--s3-user2": _output_contains(["id", "minhaz"], "(minhaz)", "user minhaz exists"),
    # linux-user-and-group-management step 3
    "02-linux-user-and-group--s3-user3": _output_contains(["id", "yasin"], "(yasin)", "user yasin exists"),
    # linux-user-account-management-in-linux step 3
    "03-linux-user-account-ma-s3-user1": _output_contains(["id", "joker"], "(joker)", "user joker exists"),
    # linux-user-account-management-in-linux step 4
    "03-linux-user-account-ma-s4-user1": _output_contains(["id", "bob"], "(bob)", "user bob exists"),
    # linux-user-account-management-in-linux step 8
    "03-linux-user-account-ma-s8-grou1": _output_contains(["id", "joker"], "sudo", "joker is in group sudo"),
    # linux-user-account-management-in-linux step 8
    "03-linux-user-account-ma-s8-dir2": _dir_exists("/home/shiyanlou", "directory shiyanlou exists"),
    # linux-user-account-management-in-linux step 8
    "03-linux-user-account-ma-s8-mode3": _mode_equals("/home/shiyanlou", "700", "mode of shiyanlou is 700"),
    # linux-managing-sudo-access-for-system-administrati step 5
    "04-linux-managing-sudo-a-s5-grou1": _exit0(["getent", "group", "superadmin"], "group superadmin exists"),
    # linux-managing-sudo-access-for-system-administrati step 5
    "04-linux-managing-sudo-a-s5-user2": _output_contains(["id", "serviceop"], "(serviceop)", "user serviceop exists"),
    # linux-managing-sudo-access-for-system-administrati step 5
    "04-linux-managing-sudo-a-s5-user3": _output_contains(["id", "rootuser"], "(rootuser)", "user rootuser exists"),
    # linux-understanding-etc-skel-in-linux step 5
    "05-linux-understanding-e-s5-user1": _output_contains(["id", "testuser"], "(testuser)", "user testuser exists"),
    # linux-understanding-etc-skel-in-linux step 6
    "05-linux-understanding-e-s6-user1": _output_contains(["id", "testuser2"], "(testuser2)", "user testuser2 exists"),
    # linux-understanding-etc-skel-in-linux step 6
    "05-linux-understanding-e-s6-user2": _output_contains(["id", "testuser3"], "(testuser3)", "user testuser3 exists"),
    # linux-understanding-etc-skel-in-linux step 7
    "05-linux-understanding-e-s7-user1": _output_contains(["id", "testuser4"], "(testuser4)", "user testuser4 exists"),
    # linux-understanding-etc-skel-in-linux step 7
    "05-linux-understanding-e-s7-user2": _output_contains(["id", "testuser5"], "(testuser5)", "user testuser5 exists"),
    # linux-understanding-etc-skel-in-linux step 7
    "05-linux-understanding-e-s7-dir3": _dir_exists("/home/testuser5", "directory testuser5 exists"),
    # linux-user-modification step 2
    "06-linux-user-modificati-s2-user1": _output_contains(["id", "testuser"], "(testuser)", "user testuser exists"),
    # linux-user-modification step 2
    "06-linux-user-modificati-s2-grou2": _exit0(["getent", "group", "testgroup"], "group testgroup exists"),
    # linux-user-modification step 6
    "06-linux-user-modificati-s6-user1": _output_contains(["id", "customuser"], "(customuser)", "user customuser exists"),
    # linux-mastering-linux-file-permissions step 4
    "07-linux-mastering-linux-s4-grou1": _exit0(["getent", "group", "dev"], "group dev exists"),
    # linux-mastering-linux-file-permissions step 4
    "07-linux-mastering-linux-s4-grou2": _exit0(["getent", "group", "ops"], "group ops exists"),
    # linux-mastering-linux-file-permissions step 4
    "07-linux-mastering-linux-s4-grou3": _exit0(["getent", "group", "qa"], "group qa exists"),
    # linux-mastering-linux-file-permissions step 5
    "07-linux-mastering-linux-s5-file1": _file_exists("/tmp/testfile", "file testfile exists"),
    # linux-mastering-linux-file-permissions step 5
    "07-linux-mastering-linux-s5-file2": _file_exists("/home/poridhian/code/projects/ProjectX/project_env.sh", "file project_env.sh exists"),
    # linux-mastering-linux-file-permissions step 5
    "07-linux-mastering-linux-s5-file3": _file_exists("/tmp/testfile_027", "file testfile_027 exists"),
    # linux-mastering-linux-file-permissions step 6
    "07-linux-mastering-linux-s6-mode1": _mode_equals("/home/poridhian/code/projects/ProjectX", "775", "mode of ProjectX is 775"),
    # linux-mastering-linux-file-permissions step 6
    "07-linux-mastering-linux-s6-mode2": _mode_equals("/home/poridhian/code/projects/ProjectX/src", "770", "mode of src is 770"),
    # linux-mastering-linux-file-permissions step 6
    "07-linux-mastering-linux-s6-mode3": _mode_equals("/home/poridhian/code/projects/ProjectX/config", "770", "mode of config is 770"),
    # linux-mastering-linux-file-permissions step 8
    "07-linux-mastering-linux-s8-cont1": _file_contains("/home/poridhian/code/projects/ProjectX/src/main.c", "// Main application logic", "main.c contains expected text"),
    # linux-mastering-linux-file-permissions step 8
    "07-linux-mastering-linux-s8-cont2": _file_contains("/home/poridhian/code/projects/ProjectX/config/app.conf", "db_host=db-01", "app.conf contains expected text"),
    # linux-mastering-linux-file-permissions step 8
    "07-linux-mastering-linux-s8-cont3": _file_contains("/home/poridhian/code/projects/ProjectX/docs/README.md", "# Documentation", "README.md contains expected text"),
    # linux-system-logging-and-monitoring step 4
    "09-linux-system-logging--s4-dir1": _dir_exists("/var/log/apptrack", "directory apptrack exists"),
    # docker-running-an-nginx-web-server-in-a-docker-cont step 3
    "01-docker-running-an-ngi-s3-dock1": _output_contains(["docker", "images", "--format", "{{.Repository}}:{{.Tag}}"], "nginx:latest", "image nginx:latest present"),
    # docker-running-an-nginx-web-server-in-a-docker-cont step 3
    "01-docker-running-an-ngi-s3-dir2": _dir_exists("/root/nginx/html", "directory html exists"),
    # docker-running-an-nginx-web-server-in-a-docker-cont step 3
    "01-docker-running-an-ngi-s3-dock3": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "my-nginx", "container my-nginx exists"),
    # docker-running-an-nginx-web-server-in-a-docker-cont step 4
    "01-docker-running-an-ngi-s4-dock1": _docker_absent("my-nginx", "container my-nginx removed"),
    # docker-the-lifecycle-of-a-container step 2
    "02-docker-the-lifecycle--s2-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "percy", "container percy exists"),
    # docker-the-lifecycle-of-a-container step 4
    "02-docker-the-lifecycle--s4-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "percy", "container percy exists"),
    # docker-the-lifecycle-of-a-container step 6
    "02-docker-the-lifecycle--s6-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "percy", "container percy exists"),
    # docker-the-lifecycle-of-a-container step 8
    "02-docker-the-lifecycle--s8-dock1": _docker_absent("percy", "container percy removed"),
    # docker-differentiating-docker-stop-vs-kill step 3
    "03-docker-differentiatin-s3-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "graceful-termination", "container graceful-termination exists"),
    # docker-differentiating-docker-stop-vs-kill step 4
    "03-docker-differentiatin-s4-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "force-termination", "container force-termination exists"),
    # docker-container-restart-policies step 2
    "04-docker-container-rest-s2-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "neversaydie", "container neversaydie exists"),
    # docker-container-restart-policies step 3
    "04-docker-container-rest-s3-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "always", "container always exists"),
    # docker-container-restart-policies step 3
    "04-docker-container-rest-s3-dock2": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "unless-stopped", "container unless-stopped exists"),
    # docker-container-restart-policies step 4
    "04-docker-container-rest-s4-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "on-failure", "container on-failure exists"),
    # docker-automatic-restart-of-docker-containers step 4
    "05-docker-automatic-rest-s4-dock1": _output_contains(["docker", "ps", "-a", "--format", "{{.Names}}"], "backoff-detector", "container backoff-detector exists"),
    # --- AUTO-WIRED LAB CHECKS END ---
    # --- manual packs: compose deployments + performance basics ---
    "compose-intro-web-up": _compose_service_up("web", "compose web service is running"),
    "compose-intro-redis-up": _compose_service_up("redis", "compose redis service is running"),
    "compose-deploy-webfe-up": _compose_service_up("web-fe", "compose web-fe service is running"),
    "perf-uptime-ran": _output_contains(["uptime"], "load average", "uptime shows load average"),
    "perf-vmstat-ran": _output_contains(["vmstat", "1", "2"], "swpd", "vmstat reports memory columns"),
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
