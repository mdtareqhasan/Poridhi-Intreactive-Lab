"""Terminal WebSocket gateway (§6.4 / §20.6).

Tickets are HMAC-signed, 60s, single-use (`jti` consumed). Frames are JSON:
client `{t:"input"|"resize"}`, server `{t:"output"|"state"|"error"}`.
"""

from __future__ import annotations

import hmac
import hashlib
import json
import logging
import secrets
import time
from base64 import urlsafe_b64encode

from ..config import settings

log = logging.getLogger("puku.terminal")

TICKET_TTL_SECONDS = 60
MAX_FRAME_BYTES = 16 * 1024
OUTPUT_CHUNK = 8192

# jti -> (expires_at, session_id, user_id) — single-use, in-process (MVP: one backend).
_ISSUED: dict[str, tuple[float, str, str]] = {}


class TicketError(Exception):
    pass


def issue_ticket(session_id: str, user_id: str) -> dict:
    jti = secrets.token_urlsafe(16)
    expires = time.time() + TICKET_TTL_SECONDS
    _ISSUED[jti] = (expires, session_id, user_id)
    payload = f"{session_id}|{user_id}|{int(expires)}|{jti}"
    mac = hmac.new(settings.session_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    ticket = urlsafe_b64encode(f"{payload}|{mac}".encode()).decode()
    return {
        "ticket": ticket,
        "wsPath": f"/ws/sessions/{session_id}/terminal",
        "expiresInSec": TICKET_TTL_SECONDS,
    }


def consume_ticket(ticket: str, session_id: str, user_id: str) -> None:
    try:
        raw = ticket.encode()
        from base64 import urlsafe_b64decode

        decoded = urlsafe_b64decode(raw).decode()
        sid, uid, expires, jti, mac = decoded.split("|")
    except Exception as exc:
        raise TicketError("malformed ticket") from exc

    payload = f"{sid}|{uid}|{expires}|{jti}"
    expected = hmac.new(settings.session_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected):
        raise TicketError("bad signature")
    if sid != session_id or uid != user_id:
        raise TicketError("ticket does not match this session")
    if int(expires) < time.time():
        raise TicketError("ticket expired")
    issued = _ISSUED.pop(jti, None)
    if issued is None:
        raise TicketError("ticket already used")
    if issued[1] != session_id:
        raise TicketError("ticket is not for this session")


def parse_frame(raw: str) -> dict:
    if len(raw.encode()) > MAX_FRAME_BYTES:
        raise TicketError("frame too large")
    try:
        frame = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise TicketError("malformed frame") from exc
    if not isinstance(frame, dict) or "t" not in frame:
        raise TicketError("malformed frame")
    return frame


def chunk_output(data: bytes) -> list[str]:
    text = data.decode("utf-8", "replace")
    return [text[i : i + OUTPUT_CHUNK] for i in range(0, len(text), OUTPUT_CHUNK)] or [""]
