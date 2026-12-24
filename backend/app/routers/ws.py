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
        session.last_seen_at = utcnow()
        db.commit()
    finally:
        db.close()

    exec_id = None
    sock = None
    try:
        exec_id = await asyncio.to_thread(docker.attach_pty, container_ref, 80, 24)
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
                await asyncio.to_thread(docker.exec_write, sock, str(frame.get("data", "")).encode())
            elif frame["t"] == "resize":
                await asyncio.to_thread(
                    docker.exec_resize, exec_id, int(frame.get("cols", 80)), int(frame.get("rows", 24))
                )

    async def pump_pty() -> None:
        loop = asyncio.get_running_loop()
        while True:
            data = await loop.run_in_executor(None, sock.recv, 8192)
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
    finally:
        for task in (client_task, pty_task):
            task.cancel()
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
