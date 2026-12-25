"""Docker gateway — the ONLY module that talks to the Docker Engine (§20.2).

Hardening comes from the profile (§7.3): read-only rootfs, cap drop ALL,
no-new-privileges, user, memory/cpu/pids caps, internal network, no published ports,
no host bind-mounts, no docker socket inside the container.
"""

from __future__ import annotations

import errno
import io
import os
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from dataclasses import dataclass

from ..config import settings
from .profiles import EnvironmentProfile

_client = None


def _docker():
    global _client
    if _client is None:
        import docker  # imported lazily so unit tests never need a daemon

        _client = docker.from_env()
    return _client


class DockerUnavailable(Exception):
    pass


@dataclass
class ExecResult:
    argv: list[str]
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int

    @property
    def timed_out(self) -> bool:
        return self.exit_code == -1 and "timeout" in self.stderr.lower()


def _run_kwargs(profile: EnvironmentProfile) -> dict:
    kwargs = {
        "image": profile.image,
        "command": ["sleep", "infinity"],
        "detach": True,
        "user": profile.user,
        "working_dir": profile.workdir,
        "read_only": profile.read_only_rootfs,
        "tmpfs": profile.tmpfs,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges"],
        "mem_limit": f"{profile.mem_limit_mb}m",
        "nano_cpus": int(profile.cpu_limit * 1_000_000_000),
        "pids_limit": profile.pids_limit,
        "network": profile.network,
        "init": True,
        "log_config": {"Type": "json-file", "Config": {"max-size": "10m", "max-file": "3"}},
        # No bind mounts: every path inside the lab container is ephemeral (ADR-001).
        "volumes": {},
        "publish_all_ports": False,
        "auto_remove": False,
    }
    if profile.privileged:
        # docker-basic (DinD) deviation: the inner daemon needs full caps and mounts;
        # cap_drop/no-new-privileges would break dockerd. Still: no host mounts/ports.
        # Explicit public DNS: nested pulls fail against the embedded 127.0.0.11
        # resolver from inside DinD ("server misbehaving" on registry lookup).
        kwargs["privileged"] = True
        kwargs["cap_drop"] = []
        kwargs["security_opt"] = []
        kwargs["dns"] = ["1.1.1.1", "8.8.8.8"]
    return kwargs


def create_lab_container(profile: EnvironmentProfile, labels: dict[str, str]) -> str:
    """Create + start the session container. Returns the container id (the `container_ref`)."""
    try:
        client = _docker()
        container = client.containers.run(**_run_kwargs(profile), labels=labels)
        return container.id
    except DockerUnavailable:
        raise
    except Exception as exc:  # docker.errors.DockerException and friends
        raise DockerUnavailable(f"container create failed: {exc}") from exc


def wait_ready(container_ref: str, profile: EnvironmentProfile, timeout_s: float = 180.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        result = exec_argv(container_ref, list(profile.ready_probe_argv), timeout=5)
        if result.exit_code == 0 and "ready" in result.stdout:
            return True
        time.sleep(0.15)
    return False


class ExecTimeout(Exception):
    """The exec did not finish inside the configured deadline."""


# Where a stateful check must run: the student's prompt lives in the PTY's shell, and a
# `cd` there does not change the container's configured WorkingDir. A diagration that
# inspects the filesystem (/home/student/...) is path-agnostic and uses the profile's
# working directory. `workdir=None` means "use the session's own working directory".
CHECK_WORKDIR: dict[str, str | None] = {
    "now-in-tmp": "/tmp",
}


def exec_argv(
    container_ref: str,
    argv: list[str],
    timeout: int = 10,
    workdir: str | None = None,
) -> ExecResult:
    """Fixed-argv exec inside the lab container — never a shell string from content (§9.1).

    The Docker SDK's `exec_start` has no timeout argument, so the deadline is enforced
    here with a worker thread. A hang becomes a FAIL with `stderr="timeout"`, never a
    silent pass (Diagram 13).
    """
    started = time.perf_counter()
    try:
        container = _docker().containers.get(container_ref)
        api = _docker().api
        exec_id = api.exec_create(
            container.id,
            cmd=argv,
            stdout=True,
            stderr=True,
            tty=False,
            workdir=workdir or profile_workdir(container),
        )["Id"]
    except Exception as exc:
        return ExecResult(
            argv=argv,
            exit_code=-1,
            stdout="",
            stderr=str(exc)[:400],
            duration_ms=int((time.perf_counter() - started) * 1000),
        )

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(api.exec_start, exec_id)
            output = future.result(timeout=timeout)
        inspect = api.exec_inspect(exec_id) or {}
        exit_code = inspect.get("ExitCode", -1)
        stdout, stderr = _split_streams(output)
        if inspect.get("Running") is True:
            raise ExecTimeout
        return ExecResult(
            argv=argv,
            exit_code=int(exit_code if exit_code is not None else -1),
            stdout=stdout[:8000],
            stderr=stderr[:8000],
            duration_ms=int((time.perf_counter() - started) * 1000),
        )
    except (ExecTimeout, TimeoutError, FuturesTimeout):
        return ExecResult(
            argv=argv,
            exit_code=-1,
            stdout="",
            stderr="timeout",
            duration_ms=int((time.perf_counter() - started) * 1000),
        )
    except Exception as exc:
        message = str(exc)
        if "timeout" in message.lower() or "timed out" in message.lower():
            return ExecResult(
                argv=argv, exit_code=-1, stdout="", stderr="timeout", duration_ms=timeout * 1000
            )
        return ExecResult(
            argv=argv,
            exit_code=-1,
            stdout="",
            stderr=message[:400],
            duration_ms=int((time.perf_counter() - started) * 1000),
        )
    except Exception as exc:
        message = str(exc)
        if "timed out" in message.lower() or "timeout" in message.lower():
            return ExecResult(argv=argv, exit_code=-1, stdout="", stderr="timeout", duration_ms=timeout * 1000)
        return ExecResult(
            argv=argv,
            exit_code=-1,
            stdout="",
            stderr=message[:400],
            duration_ms=int((time.perf_counter() - started) * 1000),
        )


def profile_workdir(container) -> str:
    return (container.attrs.get("Config", {}) or {}).get("WorkingDir") or "/home/student"


_MAX_HEADER_SIZE = 1024 * 1024


def _split_streams(output: bytes) -> tuple[str, str]:
    """Docker multiplexes stdout/stderr as 8-byte-framed records when tty=False.

    Some engine/transport combinations return the payload unframed, so this validates the
    framing before trusting it: a frame header must carry stream id 0/1/2 and a plausible
    size. Anything else is returned as plain output rather than silently discarded.
    """
    if not isinstance(output, bytes):
        return str(output), ""
    if not output:
        return "", ""

    stdout_buf, stderr_buf = io.BytesIO(), io.BytesIO()
    stream = io.BytesIO(output)
    frames = 0
    while True:
        header = stream.read(8)
        if len(header) < 8:
            break
        stream_id = header[0]
        size = int.from_bytes(header[4:8], "big")
        if stream_id not in (0, 1, 2) or size > _MAX_HEADER_SIZE:
            # Not Docker's multiplexed framing — treat the whole buffer as plain output.
            return output.decode("utf-8", "replace"), ""
        payload = stream.read(size)
        (stdout_buf if stream_id == 1 else stderr_buf).write(payload)
        frames += 1

    if frames == 0:
        return output.decode("utf-8", "replace"), ""
    return (
        stdout_buf.getvalue().decode("utf-8", "replace"),
        stderr_buf.getvalue().decode("utf-8", "replace"),
    )


def attach_pty(container_ref: str, cols: int, rows: int):
    """Open an interactive shell attached to the container (§20.6)."""
    container = _docker().containers.get(container_ref)
    return _docker().api.exec_create(
        container.id,
        cmd=["/bin/bash"],
        stdin=True,
        tty=True,
        stdout=True,
        stderr=True,
        workdir=profile_workdir(container),
    )["Id"]


def exec_socket(exec_id: str):
    return _docker().api.exec_start(exec_id, tty=True, socket=True, demux=False)


def exec_alive(exec_id: str | None) -> bool:
    """Is this PTY exec still running (so a reconnect can re-attach to it)?"""
    if not exec_id:
        return False
    try:
        inspect = _docker().api.exec_inspect(exec_id) or {}
        return bool(inspect.get("Running"))
    except Exception:
        return False


def _raw_socket(sock):
    """Unwrap exec-socket layers (BufferedRWPair -> SocketIO -> OS socket).

    On the VPS unix transport the returned wrapper's `write` raises
    "File or stream is not writable" (reader-only pair), which killed the PTY
    pump on the first keystroke — the terminal looked completely dead.
    """
    cur = sock
    seen: set[int] = set()
    while id(cur) not in seen:
        seen.add(id(cur))
        if callable(getattr(cur, "sendall", None)) and callable(getattr(cur, "recv", None)):
            return cur
        nxt = None
        for attr in ("raw", "_sock", "fp", "sock"):
            cand = getattr(cur, attr, None)
            if cand is not None and cand is not cur:
                nxt = cand
                break
        if nxt is None:
            break
        cur = nxt
    return None


def exec_write(sock, data: bytes) -> None:
    """Write to the exec socket returned by `exec_socket`.

    Prefer the underlying OS socket's `sendall` (see `_raw_socket`): the buffered
    wrappers returned on some transports refuse writes, while reads through them
    work fine (prompts arrive, keystrokes never echo).
    """
    raw = _raw_socket(sock)
    if raw is not None:
        raw.sendall(data)
        return
    sendall = getattr(sock, "sendall", None)
    if callable(sendall):
        sendall(data)
        return
    write = getattr(sock, "write", None)
    if callable(write):
        write(data)
        flush = getattr(sock, "flush", None)
        if callable(flush):
            flush()
        return
    sock.send(data)


def is_timeout_error(exc: BaseException) -> bool:
    """True for socket idle timeouts across transports (builtin TimeoutError,
    urllib3 ReadTimeoutError, OSError("timed out") from some socket wrappers)."""
    return (
        isinstance(exc, TimeoutError)
        or type(exc).__name__.endswith("TimeoutError")
        or "timed out" in str(exc).lower()
    )


def exec_read(sock, size: int = 8192) -> bytes:
    """Read from the exec socket.

    Three shapes come back from `exec_start(socket=True)`:
      * a raw socket — `recv` works;
      * a `socket.SocketIO` — has `read`, but buffered reads block;
      * a `BufferedRWPair` (what the SDK actually wraps on a unix transport) — `read`
        blocks indefinitely, which silently stalls the PTY pump and makes the terminal
        look dead while it clearly printed a prompt.

    Reading the underlying file descriptor avoids all buffering; fall back to `recv`
    only when no descriptor is available.
    """
    while True:
        try:
            recv = getattr(sock, "recv", None)
            if callable(recv):
                return recv(size)
            # `read1` returns as soon as *any* byte is available; plain `read(size)` waits for
            # the full buffer (or EOF) and therefore never returns for an interactive shell —
            # that is what made the terminal print a prompt but never echo what was typed.
            read1 = getattr(sock, "read1", None)
            if callable(read1):
                return read1(size)
            read = getattr(sock, "read", None)
            if callable(read):
                return read(size)
            return b""
        except Exception as exc:
            if not is_timeout_error(exc):
                raise
            # The exec socket carries a ~60s timeout (VPS logs: "terminal pty
            # closed: timed out" every minute). An idle shell is NOT EOF — retry
            # the read instead of reporting the PTY closed and dropping the client.
            continue


def exec_resize(exec_id: str, cols: int, rows: int) -> None:
    try:
        _docker().api.exec_resize(exec_id, height=rows, width=cols)
    except Exception:
        pass


def close_exec(container_ref: str | None, sock, exec_id: str | None) -> None:
    """Release a PTY exec: close the socket and terminate the shell process.

    Live sessions reconnect often (a dropped WebSocket, a refresh). Without this each
    reconnect left a `/bin/bash` behind, and a `--pids-limit 256` container eventually
    answers every new shell with "bash: fork: retry: Resource temporarily unavailable"
    — the terminal attaches but nothing can be typed.
    """
    if sock is not None:
        try:
            sock.close()
        except Exception:
            pass
    if not exec_id or not container_ref:
        return
    try:
        inspect = _docker().api.exec_inspect(exec_id) or {}
        pid = inspect.get("Pid")
        if pid and inspect.get("Running"):
            # The Engine API has no "kill exec"; signalling the PID inside the container
            # is the supported way to end a shell whose client is gone.
            exec_argv(container_ref, ["kill", "-TERM", str(pid)], timeout=5)
    except Exception:
        pass


def remove(container_ref: str) -> None:
    _ALIVE_CACHE.pop(container_ref, None)
    try:
        container = _docker().containers.get(container_ref)
        container.stop(timeout=2)
        container.remove(force=True)
    except Exception:
        pass


_ALIVE_CACHE: dict[str, tuple[float, bool]] = {}
_ALIVE_TTL_SECONDS = 3.0


def container_running(container_ref: str, timeout: float = 5.0) -> bool:
    """True when the referenced container still exists and is running.

    Bounded: this runs on every ticket mint and session read, and an unbounded Docker
    round-trip there turned a slow daemon into a 60-second nginx 504 on
    `/terminal-ticket`. A timeout is reported as "not running" so the caller can decide.
    Results are cached for a few seconds — a reconnect storm mints a ticket per second
    and would otherwise probe Docker once per request.
    """
    cached = _ALIVE_CACHE.get(container_ref)
    if cached is not None and (time.monotonic() - cached[0]) < _ALIVE_TTL_SECONDS:
        return cached[1]

    def probe() -> bool:
        container = _docker().containers.get(container_ref)
        container.reload()
        return (container.status or "").lower() == "running"

    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            alive = pool.submit(probe).result(timeout=timeout)
    except Exception:
        alive = False
    _ALIVE_CACHE[container_ref] = (time.monotonic(), alive)
    return alive


def list_managed_containers(label: str = "puku.session") -> list[tuple[str, dict[str, str]]]:
    """Used by `reconcile_on_startup` (Diagram 18, F5)."""
    try:
        client = _docker()
        out: list[tuple[str, dict[str, str]]] = []
        for container in client.containers.list(all=True, filters={"label": label}):
            out.append((container.id, dict(container.labels or {})))
        return out
    except Exception:
        return []


def container_ip(container_ref: str) -> str | None:
    try:
        container = _docker().containers.get(container_ref)
        networks = (container.attrs.get("NetworkSettings") or {}).get("Networks") or {}
        for net in networks.values():
            if net.get("IPAddress"):
                return net["IPAddress"]
    except Exception:
        pass
    return None
