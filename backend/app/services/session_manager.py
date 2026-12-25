"""Session Manager (§20.5): provision → ready → reap, plus startup reconciliation."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import SessionLocal
from ..models import CheckResultRow, SessionRow, StepProgress, utcnow
from . import docker_gateway as docker
from .profiles import UnknownProfile, get_profile

log = logging.getLogger("puku.sessions")


class SessionConflict(Exception):
    """Raised when the concurrency or state rules forbid the requested transition."""


def active_states() -> tuple[str, ...]:
    return ("requested", "provisioning", "running", "reconnecting", "checking", "passed", "failed")


def count_active_sessions(db: Session, exclude: str | None = None) -> int:
    rows = db.scalars(
        select(SessionRow).where(SessionRow.state.in_(active_states()))
    ).all()
    return len([r for r in rows if r.id != exclude])


def ensure_step_rows(db: Session, session: SessionRow, step_ids: list[str]) -> None:
    existing = {
        row.step_id
        for row in db.scalars(select(StepProgress).where(StepProgress.session_id == session.id)).all()
    }
    for step_id in step_ids:
        if step_id in existing:
            continue
        db.add(
            StepProgress(
                session_id=session.id,
                step_id=step_id,
                status="not_started",
                attempts=0,
            )
        )
    db.commit()


def provision(db: Session, session: SessionRow, *, profile_id: str) -> SessionRow:
    """Create the restricted container for the session, retrying once (Diagram 18, F1)."""
    profile = get_profile(profile_id)
    labels = {
        "puku.session": session.id,
        "puku.user": session.user_id,
        "puku.profile": profile.id,
    }
    last_error: str | None = None
    for attempt in range(2):
        try:
            container_ref = docker.create_lab_container(profile, labels)
            session.container_ref = container_ref
            session.machine = profile.display_label
            if not docker.wait_ready(container_ref, profile):
                raise docker.DockerUnavailable("profile readiness probe timed out")
            session.vm_ip = docker.container_ip(container_ref)
            session.state = "running"
            session.started_at = utcnow()
            session.ends_at = session.started_at + timedelta(minutes=settings.session_duration_min_default)
            session.error = None
            db.commit()
            log.info("session %s running (attempt %s)", session.id, attempt + 1)
            return session
        except docker.DockerUnavailable as exc:
            last_error = str(exc)
            log.warning("provision attempt %s failed for %s: %s", attempt + 1, session.id, exc)
            if session.container_ref:
                docker.remove(session.container_ref)
                session.container_ref = None
    session.state = "error"
    session.error = last_error
    db.commit()
    return session


def end(db: Session, session: SessionRow) -> SessionRow:
    if session.state in {"ended", "expired"}:
        return session
    session.state = "ending"
    db.commit()
    # Kill the persistent PTY shell before the container goes away.
    try:
        from . import pty_manager

        pty_manager.close_session(session.id)
    except Exception:  # pragma: no cover - best effort only
        log.warning("pty close on session end failed", exc_info=True)
    if session.container_ref:
        docker.remove(session.container_ref)
        session.container_ref = None
    session.state = "ended"
    session.ended_at = utcnow()
    db.commit()
    return session


def _last_activity(db: Session, session: SessionRow) -> datetime:
    """Latest sign of life for a session that is still occupying the concurrency slot."""
    marks: list[datetime] = []
    for value in (
        session.last_seen_at,
        session.started_at,
        session.created_at,
    ):
        if value:
            marks.append(_aware(value))
    for row in db.scalars(select(StepProgress).where(StepProgress.session_id == session.id)).all():
        for value in (row.started_at, row.passed_at):
            if value:
                marks.append(_aware(value))
    last_check = db.scalar(
        select(CheckResultRow.created_at)
        .where(CheckResultRow.session_id == session.id)
        .order_by(CheckResultRow.created_at.desc())
        .limit(1)
    )
    if last_check:
        marks.append(_aware(last_check))
    return max(marks) if marks else datetime.now(timezone.utc)


def container_alive(session: SessionRow) -> bool:
    """Is the session's container still there and running?

    The row can outlive its container (manual `docker rm`, a host reboot, a crash).
    Returning that row to the client gives a session whose terminal can only fail with
    "No such container", so the caller releases it and provisions a fresh one instead.
    """
    if not session.container_ref:
        return False
    try:
        return docker.container_running(session.container_ref)
    except Exception:
        return False


def activate_server(session: SessionRow, profile_id: str) -> tuple[bool, str]:
    """Run the profile's fixed "Activate Server" argv inside the running container.

    The argv comes from the server-side profile, never from lab content (§9.1). A
    profile without one has nothing to start, which the caller reports as a message
    rather than an error. Returns (ok, human-readable message).
    """
    try:
        profile = get_profile(profile_id)
    except UnknownProfile as exc:
        return False, str(exc)
    argv = profile.activate_server_argv
    if not argv:
        return True, "This lab has no service to activate — the shell is ready."
    if not session.container_ref:
        return False, "This session has no container — start the lab again."

    result = docker.exec_argv(session.container_ref, list(argv), timeout=60)
    if result.exit_code == 0:
        return True, (result.stdout.strip() or "server active")
    detail = (result.stderr or result.stdout or "").strip()
    if result.timed_out:
        detail = "timed out waiting for the service"
    return False, detail[:300] or "the server did not start"


def release_stale_sessions(db: Session, min_age_min: int) -> list[SessionRow]:
    """End sessions nobody is talking to any more, so the single slot is not held hostage.

    The reaper only looks at `ends_at` (60 min) and 15-min idleness, which means one
    student who closes the tab leaves every other student stuck on "Activate lab".
    Called before the concurrency gate with a shorter grace.
    """
    if min_age_min <= 0:
        return []
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=min_age_min)
    released: list[SessionRow] = []
    for session in db.scalars(select(SessionRow).where(SessionRow.state.in_(active_states()))).all():
        if _last_activity(db, session) < cutoff:
            end(db, session)
            released.append(session)
            log.info("released stale session %s (no contact for %s min)", session.id, min_age_min)
    return released


def reap_once(db: Session) -> int:
    """Stop sessions past `ends_at` or idle past the timeout (Diagram 18, F6)."""
    now = datetime.now(timezone.utc)
    reaped = 0
    for session in db.scalars(select(SessionRow).where(SessionRow.state.in_(active_states()))).all():
        expired = session.ends_at and _aware(session.ends_at) < now
        idle_cutoff = now - timedelta(minutes=settings.idle_timeout_min)
        idle = session.last_seen_at and _aware(session.last_seen_at) < idle_cutoff
        if expired or idle:
            end(db, session)
            reaped += 1
    return reaped


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def reconcile_on_startup() -> None:
    """Diagram 18 F5: containers with our label but no live session are removed."""
    db = SessionLocal()
    try:
        managed = docker.list_managed_containers("puku.session")
        known = {
            s.container_ref: s
            for s in db.scalars(select(SessionRow).where(SessionRow.container_ref.isnot(None))).all()
        }
        for container_ref, labels in managed:
            session = known.get(container_ref)
            if session is None:
                docker.remove(container_ref)
                continue
            if session.state == "provisioning":
                session.state = "error"
                session.error = "backend restarted during provisioning"
        for session in db.scalars(select(SessionRow).where(SessionRow.state == "provisioning")).all():
            if not session.container_ref:
                session.state = "error"
                session.error = "backend restarted during provisioning"
        db.commit()
    finally:
        db.close()


async def reaper_loop() -> None:  # pragma: no cover - background task
    while True:
        await asyncio.sleep(settings.reaper_tick_seconds)
        db = SessionLocal()
        try:
            reaped = reap_once(db)
            if reaped:
                log.info("reaped %s expired session(s)", reaped)
        except Exception:  # never let the reaper die
            log.exception("reaper tick failed")
        finally:
            db.close()
