"""Terminal WebSocket route (§6.4)."""

from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from ..auth import read_session_cookie
from ..config import settings
from ..db import SessionLocal
from ..models import SessionRow, utcnow
from ..services import docker_gateway as docker
from ..services import terminal_gateway

log = logging.getLogger("puku.ws")

router = APIRouter()


@router.websocket("/ws/sessions/{session_id}/terminal")
async def terminal_ws(websocket: WebSocket, session_id: str) -> None:
    await websocket.accept()
    ticket = websocket.query_params.get("ticket", "")
    cookie = websocket.cookies.get(settings.cookie_name)

    user_id = read_session_cookie(cookie) if cookie else None
    if not user_id:
        await websocket.send_text(json.dumps({"t": "error", "code": 4401, "message": "not authenticated"}))
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        session = db.scalar(
            select(SessionRow).where(SessionRow.id == session_id, SessionRow.user_id == user_id)
        )
        if not session:
            await websocket.send_text(json.dumps({"t": "error", "code": 4404, "message": "session not found"}))
            await websocket.close(code=4404)
            return
        if session.state not in {"running", "reconnecting"}:
            await websocket.send_text(
                json.dumps({"t": "error", "code": 4409, "message": f"session is {session.state}"})
            )
            await websocket.close(code=4409)
            return
        try:
            terminal_gateway.consume_ticket(ticket, session.id, user_id)
        except terminal_gateway.TicketError as exc:
            await websocket.send_text(json.dumps({"t": "error", "code": 4401, "message": str(exc)}))
            await websocket.close(code=4401)
            return

        container_ref = session.container_ref
        stored_exec = session.pty_exec_id
        if not container_ref:
            await websocket.send_text(
                json.dumps({"t": "error", "code": 4409, "message": "session has no container"})
            )
            await websocket.close(code=4409)
            return
        # Container deleted / host restarted while the row still says running:
        # mark the session error and close terminally (4409) instead of letting
        # the client reconnect-loop on repeated 4500 attach failures.
        container_gone = False
        try:
            container_gone = not await asyncio.to_thread(docker.container_running, container_ref)
        except Exception:
            container_gone = True
        if container_gone:
            session.state = "error"
            session.error = "lab container no longer exists (deleted or host restarted) — start the lab again"
            db.commit()
            db.close()
            await websocket.send_text(
                json.dumps({"t": "error", "code": 4409, "message": "lab environment ended — start the lab again"})
            )
            await websocket.close(code=4409)
            return
        # Throttle the last_seen write: a reconnect storm must not take a SQLite
        # write lock on every attempt (that starved the reaper and other writers).
        now = utcnow()
        seen = session.last_seen_at
        if seen is None or (now - seen).total_seconds() > 30:
            session.last_seen_at = now
            db.commit()
    finally:
        db.close()

    exec_id = None
    sock = None
    try:
        # Re-attach to the session's existing shell when it is still alive: a fresh
        # `bash` on every reconnect printed another prompt line, so a page left open
        # slowly filled the terminal with prompts.
        reusable = stored_exec if await asyncio.to_thread(docker.exec_alive, stored_exec) else None
        exec_id = reusable or await asyncio.to_thread(docker.attach_pty, container_ref, 80, 24)
        if reusable is None:
            db = SessionLocal()
            try:
                row = db.get(SessionRow, session_id)
                if row is not None:
                    row.pty_exec_id = exec_id
                    db.commit()
            finally:
                db.close()
        sock = await asyncio.to_thread(docker.exec_socket, exec_id)
    except Exception as exc:
        await websocket.send_text(json.dumps({"t": "error", "code": 4500, "message": f"attach failed: {exc}"}))
        await websocket.close(code=4500)
        return

    await websocket.send_text(json.dumps({"t": "state", "state": "running"}))

    async def pump_client() -> None:
        while True:
            raw = await websocket.receive_text()
            try:
                frame = terminal_gateway.parse_frame(raw)
            except terminal_gateway.TicketError as exc:
                await websocket.send_text(json.dumps({"t": "error", "code": 4401, "message": str(exc)}))
                await websocket.close(code=4401)
                return
            if frame["t"] == "input":
                data = str(frame.get("data", "")).encode()
                if not data:
                    continue
                try:
                    await asyncio.to_thread(docker.exec_write, sock, data)
                except Exception as exc:
                    # The exec socket is gone (container stopped, PTY closed). Ending the
                    # pump lets the client reconnect with a fresh ticket instead of the
                    # connection hanging open with input silently dropped.
                    log.warning("terminal input failed: %s", exc)
                    return
            elif frame["t"] == "resize":
                await asyncio.to_thread(
                    docker.exec_resize, exec_id, int(frame.get("cols", 80)), int(frame.get("rows", 24))
                )

    async def pump_pty() -> None:
        loop = asyncio.get_running_loop()
        while True:
            try:
                data = await loop.run_in_executor(None, docker.exec_read, sock, 8192)
            except TimeoutError:
                continue  # idle-socket timeout, not EOF (exec_read also retries internally)
            except Exception as exc:
                # EOF on a named pipe / socket surfaces as an exception, not b"" — that
                # is the normal end of a shell session, not a crash.
                log.info("terminal pty closed: %s", exc)
                return
            if not data:
                return
            for chunk in terminal_gateway.chunk_output(data):
                await websocket.send_text(json.dumps({"t": "output", "data": chunk}))

    client_task = asyncio.create_task(pump_client())
    pty_task = asyncio.create_task(pump_pty())
    try:
        done, pending = await asyncio.wait({client_task, pty_task}, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        for task in done:
            exc = task.exception()
            if exc and not isinstance(exc, WebSocketDisconnect):
                log.warning("terminal pump ended: %s", exc)
        # Drop the client too, so it reconnects with a fresh ticket instead of holding a
        # half-open socket whose input goes nowhere. 4000 (normal) is what the frontend
        # treats as "socket ended, mint a new ticket and come back".
        try:
            await websocket.close(code=4000)
        except Exception:
            pass
    finally:
        for task in (client_task, pty_task):
            task.cancel()
        # Keep the shell alive across a reconnect (§6.4: "the PTY persists in the
        # container"): closing the socket is enough, and the next connect re-attaches to
        # the same exec via `pty_exec_id`. Killing it here is what made every reconnect
        # print a fresh prompt and lose the student's `cd`/files.
        try:
            if sock is not None:
                sock.close()
        except Exception:
            pass
        # PTY persists in the container (§6.4): a reconnect re-attaches with a new ticket.
        db = SessionLocal()
        try:
            row = db.get(SessionRow, session_id)
            if row and row.state == "running":
                row.state = "reconnecting"
                row.last_seen_at = utcnow()
                db.commit()
        finally:
            db.close()
