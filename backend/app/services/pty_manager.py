"""Backend-owned persistent PTY per lab session.

Docker exec can be started exactly once (`exec_start` on an already-running exec
fails with "exec command ... is already running"), so a WebSocket reconnect can
never re-attach by calling exec_start again — that error text is what used to
flood the student's terminal. Instead the exec+socket are created once here,
a reader thread owns the socket for the session's whole life, and every
WebSocket connect merely subscribes to the output stream (with replay of the
recent buffer). Disconnecting a browser tab leaves the shell running (§6.4);
closing the session (`close_session`, called from session end/reap) kills it.
"""

from __future__ import annotations

import asyncio
import logging
import threading

from . import docker_gateway as docker
from . import terminal_gateway

log = logging.getLogger("puku.pty")

_BUFFER_LIMIT = 64 * 1024


class _SessionPty:
    def __init__(self, session_id: str, container_ref: str, loop: asyncio.AbstractEventLoop):
        self.session_id = session_id
        self.container_ref = container_ref
        self.loop = loop
        self.exec_id: str | None = None
        self.sock = None
        self._buffer = bytearray()
        self._lock = threading.Lock()
        self._subscribers: set[asyncio.Queue] = set()
        self._closed = False
        self._reader: threading.Thread | None = None

    def start(self) -> None:
        self.exec_id = docker.attach_pty(self.container_ref, 80, 24)
        self.sock = docker.exec_socket(self.exec_id)
        try:
            docker.exec_write(self.sock, b"\n")  # prime: shell draws its first prompt
        except Exception:  # pragma: no cover - best effort only
            log.warning("pty prime failed for session %s", self.session_id, exc_info=True)
        self._reader = threading.Thread(
            target=self._read_loop, name=f"pty-{self.session_id[:12]}", daemon=True
        )
        self._reader.start()

    # -- reader thread ------------------------------------------------------
    def _read_loop(self) -> None:
        try:
            while not self._closed:
                try:
                    data = docker.exec_read(self.sock, 8192)
                except Exception as exc:
                    if docker.is_timeout_error(exc):
                        continue  # idle-socket timeout, not EOF (exec_read retries too)
                    if not self._closed:
                        log.info("pty reader ended for session %s: %s", self.session_id, exc)
                    break
                if not data:
                    break
                for chunk in terminal_gateway.chunk_output(data):
                    self._broadcast(chunk)
        finally:
            # Reader death (EOF/socket error) must be visible: mark closed so the
            # next subscribe replaces this PTY instead of reusing a dead shell
            # whose terminal silently eats keystrokes, and wake subscribers with
            # a poison pill so their WebSocket closes and reconnects cleanly.
            if not self._closed:
                self._closed = True
                with self._lock:
                    subscribers = list(self._subscribers)
                for queue in subscribers:
                    try:
                        self.loop.call_soon_threadsafe(self._offer, queue, None)
                    except RuntimeError:
                        pass

    def _broadcast(self, text: str) -> None:
        raw = text.encode() if isinstance(text, str) else text
        with self._lock:
            self._buffer.extend(raw)
            if len(self._buffer) > _BUFFER_LIMIT:
                del self._buffer[: len(self._buffer) - _BUFFER_LIMIT]
            subscribers = list(self._subscribers)
        for queue in subscribers:
            try:
                self.loop.call_soon_threadsafe(self._offer, queue, text)
            except RuntimeError:
                pass  # loop closed (server shutdown)

    @staticmethod
    def _offer(queue: asyncio.Queue, text: str) -> None:
        try:
            queue.put_nowait(text)
        except asyncio.QueueFull:
            try:
                queue.get_nowait()  # drop oldest — a live terminal beats a complete log
            except asyncio.QueueEmpty:
                pass
            try:
                queue.put_nowait(text)
            except asyncio.QueueFull:
                pass

    # -- async side -----------------------------------------------------------
    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=512)
        with self._lock:
            replay = bytes(self._buffer)
            self._subscribers.add(queue)
        if replay:
            for chunk in terminal_gateway.chunk_output(replay):
                queue.put_nowait(chunk)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        with self._lock:
            self._subscribers.discard(queue)

    def buffer_text(self, limit: int = 2000) -> str:
        """Recent terminal output as text — the AI context's terminal excerpt (§8)."""
        with self._lock:
            raw = bytes(self._buffer)
        text = raw.decode("utf-8", "replace")
        return text[-limit:] if limit else text

    def write(self, data: bytes) -> None:
        docker.exec_write(self.sock, data)

    def resize(self, cols: int, rows: int) -> None:
        docker.exec_resize(self.exec_id, cols, rows)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            docker.close_exec(self.container_ref, self.sock, self.exec_id)
        except Exception:  # pragma: no cover - best effort only
            log.warning("pty close failed for session %s", self.session_id, exc_info=True)


_lock = threading.Lock()
_sessions: dict[str, _SessionPty] = {}


def get_or_create(session_id: str, container_ref: str, loop: asyncio.AbstractEventLoop) -> _SessionPty:
    """Return the session's live PTY, creating + starting it on first use.

    Blocking (exec create/start): call via `asyncio.to_thread` from async code.
    """
    with _lock:
        existing = _sessions.get(session_id)
        if (
            existing is not None
            and existing.container_ref == container_ref
            and not existing._closed
            and (existing._reader is None or existing._reader.is_alive())
        ):
            return existing
        pty = _SessionPty(session_id, container_ref, loop)
        pty.start()
        _sessions[session_id] = pty
        return pty


def buffer_text(session_id: str, limit: int = 2000) -> str:
    """Terminal tail for AI context; empty when no PTY was ever activated."""
    with _lock:
        pty = _sessions.get(session_id)
    return pty.buffer_text(limit) if pty is not None else ""


def close_session(session_id: str) -> None:
    with _lock:
        pty = _sessions.pop(session_id, None)
    if pty is not None:
        pty.close()
