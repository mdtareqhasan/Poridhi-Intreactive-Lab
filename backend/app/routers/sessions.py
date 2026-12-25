"""Session lifecycle, checks, AI, quiz, report endpoints (§10.3).

Every query is owner-scoped: a foreign id returns 404, never 403 (no existence leak, §6.3).
"""

from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..config import settings
from ..db import get_db
from ..models import (
    AiMessageRow,
    QuizAttemptRow,
    ReportRow,
    SessionRow,
    StepProgress,
    User,
    utcnow,
)
from ..services import ai_context, catalog, pty_manager, session_manager, terminal_gateway, verification
from ..services.ai_provider import ProviderUnavailable, get_provider
from ..services.profiles import UnknownProfile, get_profile

router = APIRouter(prefix="/api", tags=["sessions"])

LIVE_STATES = {"requested", "provisioning", "running", "reconnecting", "checking", "passed", "failed"}


class CreateSessionIn(BaseModel):
    labId: str


class CheckIn(BaseModel):
    stepId: str


class AiIn(BaseModel):
    mode: str = "explain"
    message: str = ""
    stepId: str | None = None


class QuizIn(BaseModel):
    blockId: str
    answers: list[int] = Field(default_factory=list)


def serialize(session: SessionRow, db: Session) -> dict:
    steps = verification.step_statuses(db, session.id)
    return {
        "id": session.id,
        "labId": session.lab_id,
        "labVersion": session.lab_version,
        "state": session.state,
        "endsAt": session.ends_at.isoformat() if session.ends_at else None,
        "createdAt": session.created_at.isoformat() if session.created_at else None,
        "machine": session.machine,
        "vmIp": session.vm_ip,
        "steps": steps,
    }


def owned_session(db: Session, session_id: str, user: User) -> SessionRow:
    session = db.scalar(
        select(SessionRow).where(SessionRow.id == session_id, SessionRow.user_id == user.id)
    )
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    return session


@router.post("/sessions", status_code=201)
def create_session(body: CreateSessionIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    try:
        spec = catalog.resolve_spec(body.labId, None)
    except Exception:
        raise HTTPException(status_code=404, detail="lab not found")

    # Reuse a live session for the same lab+user (idempotent activate).
    existing = db.scalar(
        select(SessionRow).where(
            SessionRow.user_id == user.id,
            SessionRow.lab_id == body.labId,
            SessionRow.state.in_(LIVE_STATES),
        )
    )
    if existing:
        if session_manager.container_alive(existing):
            return serialize(existing, db)
        # The row outlived its container (docker rm, restart). Release it so this
        # request provisions a fresh one instead of handing back a dead session.
        session_manager.end(db, existing)

    # Nobody is home: release a session whose client vanished before it blocks this user.
    session_manager.release_stale_sessions(db, settings.stale_session_grace_min)
    if session_manager.count_active_sessions(db) >= settings.lab_max_concurrent:
        holder = db.scalar(
            select(SessionRow).where(SessionRow.state.in_(LIVE_STATES)).order_by(SessionRow.created_at)
        )
        detail = "a lab session is already running (MVP allows one)"
        if holder and holder.user_id != user.id:
            ends = holder.ends_at.isoformat() if holder.ends_at else "unknown"
            detail = (
                f"another student is using the lab machine right now "
                f"(slot frees automatically; current session ends at {ends})"
            )
        raise HTTPException(status_code=409, detail=detail)

    session = SessionRow(
        user_id=user.id,
        lab_id=body.labId,
        lab_version=catalog.latest_version(db, body.labId) or "1.0.0",
        state="requested",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    session_manager.ensure_step_rows(db, session, [s.id for s in spec.steps])

    session.state = "provisioning"
    db.commit()
    try:
        profile = get_profile(spec.lab.environment.profile)
    except UnknownProfile as exc:
        session.state = "error"
        session.error = str(exc)
        db.commit()
        raise HTTPException(status_code=422, detail=str(exc))

    session = session_manager.provision(db, session, profile_id=profile.id)
    return serialize(session, db)


def _release_if_container_gone(db: Session, session: SessionRow) -> None:
    """A running/reconnecting row whose container vanished (deleted, host reboot)
    must surface as `error`, not as a live session whose terminal can only fail
    with "No such container" on every reconnect."""
    if session.state in {"running", "reconnecting"} and not session_manager.container_alive(session):
        session.state = "error"
        session.error = "lab container no longer exists (deleted or host restarted) — start the lab again"
        db.commit()


@router.get("/sessions/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    _release_if_container_gone(db, session)
    return serialize(session, db)


@router.post("/sessions/{session_id}/terminal-ticket")
def terminal_ticket(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    _release_if_container_gone(db, session)
    if session.state not in {"running", "reconnecting"}:
        raise HTTPException(status_code=409, detail=f"session is {session.state}")
    return terminal_gateway.issue_ticket(session.id, user.id)


@router.post("/sessions/{session_id}/activate-server")
def activate_server(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    """Terminal button: run the profile's fixed service-start argv in the container.

    The command comes from the server-side profile (argv in code, never content) and
    only ever touches the student's own container. A lab whose profile has no service
    answers `ok` with an explanatory message instead of an error.
    """
    session = owned_session(db, session_id, user)
    _release_if_container_gone(db, session)
    if session.state not in {"running", "reconnecting"}:
        raise HTTPException(status_code=409, detail=f"session is {session.state}")
    try:
        spec = catalog.resolve_spec(session.lab_id, None)
        profile_id = spec.lab.environment.profile
    except Exception:
        raise HTTPException(status_code=404, detail="lab not found")
    ok, message = session_manager.activate_server(session, profile_id)
    return {"ok": ok, "message": message}


@router.post("/sessions/{session_id}/checks")
def run_checks(session_id: str, body: CheckIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    spec = catalog.resolve_spec(session.lab_id, None)
    step = next((s for s in spec.steps if s.id == body.stepId), None)
    if not step:
        raise HTTPException(status_code=404, detail="step not found")
    try:
        return verification.check_step(db, session, body.stepId, step.checks)
    except verification.SessionNotRunnable as exc:
        raise HTTPException(status_code=409, detail=f"session is not runnable ({exc})")
    except verification.StepNotFound:
        raise HTTPException(status_code=404, detail="step not tracked for this session")


@router.post("/sessions/{session_id}/ai")
def ask_ai(session_id: str, body: AiIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    if body.mode not in {"explain", "hint", "debug"}:
        raise HTTPException(status_code=422, detail="mode must be explain|hint|debug")
    spec = catalog.resolve_spec(session.lab_id, None)
    step_id = body.stepId or (spec.steps[0].id if spec.steps else "")
    step = next((s for s in spec.steps if s.id == step_id), spec.steps[0])

    history_rows = db.scalars(
        select(AiMessageRow).where(AiMessageRow.session_id == session.id).order_by(AiMessageRow.created_at.desc())
    ).all()[:10]
    history = [
        {"role": r.role, "content": json.loads(r.content_json or "{}")} for r in reversed(history_rows)
    ]

    last_check = verification.latest_check(db, session.id, step.id)
    # Exhibit context = the step's diagram alt/textVersion (§8), not bare exhibit ids.
    exhibit_text = " ".join(
        (b.alt or b.exhibit or "") for b in step.blocks if b.type in {"diagram", "image"} and (b.alt or b.exhibit)
    )

    ctx = ai_context.build_context(
        lab_id=spec.lab.id,
        lab_version=session.lab_version,
        category=spec.lab.category,
        objectives=spec.lab.objectives,
        step_id=step.id,
        step_title=step.title,
        step_blocks=[b.model_dump() for b in step.blocks],
        exhibit_text=exhibit_text,
        student_message=body.message,
        # Real terminal tail from the persistent PTY (§8) — was incorrectly the
        # student's own message, so Debug never saw actual terminal output.
        terminal_tail=pty_manager.buffer_text(session.id),
        last_check=last_check,
        history=history,
    )

    db.add(
        AiMessageRow(
            session_id=session.id,
            mode=body.mode,
            role="student",
            content_json=json.dumps({"message": ctx.studentMessage}),
        )
    )
    db.commit()

    try:
        response = get_provider().complete(ctx, body.mode)
    except ProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"AI provider unavailable: {exc}")

    db.add(
        AiMessageRow(
            session_id=session.id,
            mode=body.mode,
            role="assistant",
            content_json=json.dumps(response.to_dict()),
        )
    )
    db.commit()
    return response.to_dict()


@router.post("/sessions/{session_id}/quiz")
def submit_quiz(session_id: str, body: QuizIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    spec = catalog.resolve_spec(session.lab_id, None)
    block = None
    for step in spec.steps:
        for b in step.blocks:
            if b.type == "quiz" and b.id == body.blockId:
                block = b
    if block is None:
        raise HTTPException(status_code=404, detail="quiz block not found")

    correct = [a == block.answer for a in body.answers]
    score = float(sum(1 for c in correct if c)) / max(1, len(correct))
    db.add(
        QuizAttemptRow(
            session_id=session.id,
            block_id=body.blockId,
            answers_json=json.dumps(body.answers),
            score=score,
        )
    )
    db.commit()
    return {"score": score, "total": len(body.answers), "correct": correct}


@router.post("/sessions/{session_id}/end")
def end_session(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    session = session_manager.end(db, session)
    return serialize(session, db)


@router.get("/sessions/{session_id}/report")
def get_report(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = owned_session(db, session_id, user)
    spec = catalog.resolve_spec(session.lab_id, None)
    rows = db.scalars(select(StepProgress).where(StepProgress.session_id == session.id)).all()
    by_step = {r.step_id: r for r in rows}

    started = session.started_at or session.created_at
    ended = session.ended_at or utcnow()
    total_ms = max(0, int((ended - started).total_seconds() * 1000)) if started else 0

    quiz_rows = db.scalars(
        select(QuizAttemptRow).where(QuizAttemptRow.session_id == session.id)
    ).all()
    concept_score = sum(r.score for r in quiz_rows) if quiz_rows else None
    concept_total = len(quiz_rows) if quiz_rows else None

    def _step_time_ms(row) -> int:
        # Per-step time: first-attempt -> pass (or session end / now while running).
        if row is None or not row.started_at:
            return 0
        end = row.passed_at or session.ended_at or utcnow()
        return max(0, int((end - row.started_at).total_seconds() * 1000))

    report = {
        "sessionId": session.id,
        "labId": session.lab_id,
        "labTitle": spec.lab.title,
        "state": session.state,
        "totalTimeMs": total_ms,
        "steps": [
            {
                "id": step.id,
                "title": step.title,
                "status": getattr(by_step.get(step.id), "status", "not_started"),
                "attempts": getattr(by_step.get(step.id), "attempts", 0),
                "timeMs": _step_time_ms(by_step.get(step.id)),
            }
            for step in spec.steps
        ],
        "conceptScore": concept_score,
        "conceptTotal": concept_total,
    }

    existing = db.scalar(select(ReportRow).where(ReportRow.session_id == session.id))
    if existing is None:
        db.add(
            ReportRow(
                session_id=session.id,
                summary_json=json.dumps(report),
                concept_score=concept_score,
            )
        )
    else:
        existing.summary_json = json.dumps(report)
        existing.concept_score = concept_score
    db.commit()
    return report


def _user_lab_progress(db: Session, user_id: str) -> list[dict]:
    """Per-lab progress from each lab's latest session (completion = every
    checkable step passed; checkless reading steps never block completion)."""
    sessions = db.scalars(
        select(SessionRow).where(SessionRow.user_id == user_id).order_by(SessionRow.created_at.desc())
    ).all()
    latest: dict[str, SessionRow] = {}
    for s in sessions:
        latest.setdefault(s.lab_id, s)
    out: list[dict] = []
    for lab_id, sess in latest.items():
        try:
            spec = catalog.resolve_spec(lab_id, None)
        except Exception:
            continue
        rows = {
            r.step_id: r
            for r in db.scalars(select(StepProgress).where(StepProgress.session_id == sess.id)).all()
        }
        checkable = [st for st in spec.steps if st.checks]
        passed_steps = sum(1 for st in spec.steps if (rows.get(st.id) and rows[st.id].status == "passed"))
        checkable_passed = all(rows.get(st.id) and rows[st.id].status == "passed" for st in checkable)
        attempts = sum(r.attempts for r in rows.values())
        if checkable and checkable_passed:
            status = "completed"
        elif attempts > 0 or passed_steps > 0:
            status = "in_progress"
        else:
            status = "not_started"
        quizzes = db.scalars(
            select(QuizAttemptRow).where(QuizAttemptRow.session_id == sess.id)
        ).all()
        out.append(
            {
                "labId": lab_id,
                "title": spec.lab.title,
                "category": spec.lab.category,
                "module": spec.lab.module,
                "status": status,
                "stepsPassed": passed_steps,
                "totalSteps": len(spec.steps),
                "attempts": attempts,
                "conceptScore": sum(q.score for q in quizzes) if quizzes else None,
                "conceptTotal": len(quizzes) if quizzes else None,
                "lastActivityAt": (sess.last_seen_at or sess.ended_at or sess.created_at).isoformat()
                if (sess.last_seen_at or sess.ended_at or sess.created_at)
                else None,
            }
        )
    return out


@router.get("/progress")
def get_progress(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    labs = _user_lab_progress(db, user.id)
    sessions = db.scalars(select(SessionRow).where(SessionRow.user_id == user.id)).all()
    total_ms = 0
    for s in sessions:
        start = s.started_at or s.created_at
        end = s.ended_at or utcnow()
        if start:
            total_ms += max(0, int((end - start).total_seconds() * 1000))
    return {
        "labs": labs,
        "totals": {
            "labsCompleted": sum(1 for l in labs if l["status"] == "completed"),
            "labsStarted": sum(1 for l in labs if l["status"] != "not_started"),
            "stepsPassed": sum(l["stepsPassed"] for l in labs),
            "totalAttempts": sum(l["attempts"] for l in labs),
            "totalTimeMs": total_ms,
        },
    }


@router.get("/leaderboard")
def get_leaderboard(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    entries = []
    for u in db.scalars(select(User)).all():
        labs = _user_lab_progress(db, u.id)
        entries.append(
            {
                "id": u.id,
                "email": u.email,
                "role": u.role,
                "me": u.id == user.id,
                "labsCompleted": sum(1 for l in labs if l["status"] == "completed"),
                "labsStarted": sum(1 for l in labs if l["status"] != "not_started"),
                "stepsPassed": sum(l["stepsPassed"] for l in labs),
                "conceptScore": sum(l["conceptScore"] or 0 for l in labs),
                "totalAttempts": sum(l["attempts"] for l in labs),
            }
        )
    entries.sort(
        key=lambda e: (-e["labsCompleted"], -e["stepsPassed"], -e["conceptScore"], e["totalAttempts"], e["email"])
    )
    for i, e in enumerate(entries[:20], 1):
        e["rank"] = i
    return {"leaders": entries[:20]}
