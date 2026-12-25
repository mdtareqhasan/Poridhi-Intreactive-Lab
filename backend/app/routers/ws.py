"""Terminal WebSocket route (§6.4).

The PTY itself is backend-owned per session (services/pty_manager.py): the exec
is started exactly once, a reader thread owns its socket, and each WebSocket
here merely subscribes to the output stream. Reconnecting therefore never calls
exec_start again (which the daemon rejects with "exec ... is already running"
— the text that used to flood the terminal) and never spawns a fresh prompt.
"""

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
from ..services import pty_manager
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
            pty_manager.close_session(session_id)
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

    try:
        pty = await asyncio.to_thread(
            pty_manager.get_or_create, session_id, container_ref, asyncio.get_running_loop()
        )
    except Exception as exc:
        await websocket.send_text(json.dumps({"t": "error", "code": 4500, "message": f"attach failed: {exc}"}))
        await websocket.close(code=4500)
        return

    queue = pty.subscribe()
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
                    await asyncio.to_thread(pty.write, data)
                except Exception as exc:
                    # The PTY socket is gone (container stopped): ending the pump
                    # lets the client reconnect — if the container is truly gone
                    # the prelude above marks the session error with a 4409.
                    log.warning("terminal input failed: %s", exc)
                    return
            elif frame["t"] == "resize":
                await asyncio.to_thread(
                    pty.resize, int(frame.get("cols", 80)), int(frame.get("rows", 24))
                )

    async def pump_out() -> None:
        while True:
            chunk = await queue.get()
            if chunk is None:  # PTY reader died — close so the client reconnects to a fresh PTY
                return
            await websocket.send_text(json.dumps({"t": "output", "data": chunk}))

    client_task = asyncio.create_task(pump_client())
    out_task = asyncio.create_task(pump_out())
    try:
        done, pending = await asyncio.wait({client_task, out_task}, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        for task in done:
            exc = task.exception()
            if exc and not isinstance(exc, WebSocketDisconnect):
                log.warning("terminal pump ended: %s", exc)
        try:
            await websocket.close(code=4000)
        except Exception:
            pass
    finally:
        for task in (client_task, out_task):
            task.cancel()
        # Unsubscribe only: the shell (and its scrollback buffer) stays alive for
        # the next connect (§6.4). Session end/reap closes it via pty_manager.
        pty.unsubscribe(queue)
        db = SessionLocal()
        try:
            row = db.get(SessionRow, session_id)
            if row and row.state == "running":
                row.state = "reconnecting"
                row.last_seen_at = utcnow()
                db.commit()
        finally:
            db.close()
