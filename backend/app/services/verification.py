"""Verification service — runs a step's registered checks and persists evidence (§9)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..checks import registry
from ..models import CheckResultRow, SessionRow, StepProgress, utcnow


class StepNotFound(Exception):
    pass


class SessionNotRunnable(Exception):
    pass


def _step(db: Session, session_id: str, step_id: str) -> StepProgress:
    row = db.scalar(
        select(StepProgress).where(StepProgress.session_id == session_id, StepProgress.step_id == step_id)
    )
    if not row:
        raise StepNotFound(step_id)
    return row


def check_step(db: Session, session: SessionRow, step_id: str, check_ids: list[str]) -> dict:
    """Execute the step's checks inside the session container; record results + progress."""
    if session.state not in {"running", "reconnecting", "checking"}:
        raise SessionNotRunnable(session.state)
    if not session.container_ref:
        raise SessionNotRunnable("no container")

    progress = _step(db, session.id, step_id)
    progress.attempts += 1
    attempt = progress.attempts
    if progress.status in {"not_started", "failed"}:
        progress.status = "in_progress"
        progress.started_at = progress.started_at or utcnow()

    outcomes = registry.run_checks(session.container_ref, check_ids)
    # Guide-only steps (content whose step declares no check ids, e.g. the Docker/AWS
    # labs from the docs import) have nothing to execute. They are *not* verified —
    # but they must not be marked failed either, or the student is stuck on a step
    # that can never pass. The API returns passed=False plus an explicit
    # `manual: true` + empty results so the UI can say "reading step".
    if not check_ids:
        progress.status = "in_progress" if progress.status != "passed" else progress.status
        db.commit()
        return {
            "stepId": step_id,
            "passed": False,
            "attempt": attempt,
            "results": [],
            "manual": True,
            "reason": "this step has no machine checks — follow the guide and continue",
        }
    results: list[dict] = []
    for outcome in outcomes:
        evidence = dict(outcome.evidence)
        evidence["ts"] = datetime.now(timezone.utc).isoformat()
        evidence["stdout"] = evidence.get("stdoutTruncated", "")
        evidence["stderr"] = evidence.get("stderrTruncated", "")
        db.add(
            CheckResultRow(
                session_id=session.id,
                step_id=step_id,
                check_id=outcome.check_id,
                status=outcome.status,
                evidence_json=json.dumps(evidence),
                attempt=attempt,
            )
        )
        results.append(
            {
                "checkId": outcome.check_id,
                "status": outcome.status,
                "reason": outcome.reason,
                "evidence": {
                    "argv": evidence.get("argv", []),
                    "exitCode": evidence.get("exitCode", -1),
                    "stdout": evidence.get("stdoutTruncated", ""),
                    "stderr": evidence.get("stderrTruncated", ""),
                    "durationMs": evidence.get("durationMs", 0),
                    "ts": evidence["ts"],
                },
            }
        )

    passed = bool(results) and all(r["status"] == "pass" for r in results)
    if passed:
        progress.status = "passed"
        progress.passed_at = utcnow()
    else:
        progress.status = "failed"
    db.commit()

    return {"stepId": step_id, "passed": passed, "attempt": attempt, "results": results}


def step_statuses(db: Session, session_id: str) -> list[dict]:
    rows = db.scalars(
        select(StepProgress).where(StepProgress.session_id == session_id).order_by(StepProgress.id)
    ).all()
    return [{"id": r.step_id, "status": r.status, "attempts": r.attempts} for r in rows]


def latest_check(db: Session, session_id: str, step_id: str) -> dict | None:
    row = db.scalars(
        select(CheckResultRow)
        .where(CheckResultRow.session_id == session_id, CheckResultRow.step_id == step_id)
        .order_by(CheckResultRow.created_at.desc())
    ).first()
    if not row:
        return None
    return {
        "checkId": row.check_id,
        "status": row.status,
        "evidence": json.loads(row.evidence_json or "{}"),
    }
