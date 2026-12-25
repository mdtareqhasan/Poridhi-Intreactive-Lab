"""ORM models — §10.2 ERD. Session is the hub table."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Float, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, UTCDateTime


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("usr"))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default="student")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class Lab(Base):
    __tablename__ = "labs"
    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), index=True)
    title: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(64))
    module: Mapped[str] = mapped_column(String(64))
    level: Mapped[str] = mapped_column(String(32), default="beginner")
    duration_min: Mapped[int] = mapped_column(Integer, default=60)
    order_hint: Mapped[int] = mapped_column(Integer, default=0)


class LabModule(Base):
    """A module in the catalogue. Labs carry a `module` slug; this row is what makes an
    empty or freshly authored module appear on the grid before its first lab, and what
    carries the module's display title and catalogue order (admin panel)."""

    __tablename__ = "lab_modules"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    category: Mapped[str] = mapped_column(String(64), default="")
    order_hint: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class LabVersion(Base):
    __tablename__ = "lab_versions"
    __table_args__ = (UniqueConstraint("lab_id", "version", name="uq_lab_version"),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ver"))
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id"), index=True)
    version: Mapped[str] = mapped_column(String(32))
    spec_path: Mapped[str] = mapped_column(String(512))
    sha256: Mapped[str] = mapped_column(String(64))
    published_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    published_by: Mapped[str | None] = mapped_column(String(64), nullable=True)


class SessionRow(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ses"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id"), index=True)
    lab_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    state: Mapped[str] = mapped_column(String(24), default="requested", index=True)
    container_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # The PTY exec id of the session's shell. Persisting it lets a reconnecting WebSocket
    # re-attach to the same bash instead of spawning a new one and re-printing a prompt.
    pty_exec_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    machine: Mapped[str | None] = mapped_column(String(128), nullable=True)
    vm_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class StepProgress(Base):
    __tablename__ = "step_progress"
    __table_args__ = (UniqueConstraint("session_id", "step_id", name="uq_session_step"),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("stp"))
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    step_id: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(24), default="not_started")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    passed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)


class CheckResultRow(Base):
    __tablename__ = "check_results"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("chk"))
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    step_id: Mapped[str] = mapped_column(String(128))
    check_id: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(16))
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class AiMessageRow(Base):
    __tablename__ = "ai_messages"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("aim"))
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    mode: Mapped[str] = mapped_column(String(16))
    role: Mapped[str] = mapped_column(String(16))
    content_json: Mapped[str] = mapped_column(Text, default="{}")
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class QuizAttemptRow(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("qz"))
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    block_id: Mapped[str] = mapped_column(String(128))
    answers_json: Mapped[str] = mapped_column(Text, default="[]")
    score: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class ReportRow(Base):
    __tablename__ = "reports"
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("rep"))
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True, unique=True)
    summary_json: Mapped[str] = mapped_column(Text, default="{}")
    concept_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class LabDocument(Base):
    """Authored content stored in the database, not on disk.

    One row per lab slug. `yaml_text` is the raw lab spec, validated against
    content/schema.py before every save; `status` is draft|published. Publishing
    snapshots the yaml into LabVersion (spec_hash) so an active session stays
    pinned to the exact content it started with.
    """

    __tablename__ = "lab_documents"
    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    category: Mapped[str] = mapped_column(String(64), default="linux")
    module: Mapped[str] = mapped_column(String(64), default="linux")
    yaml_text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="draft", index=True)
    sha256: Mapped[str] = mapped_column(String(64), default="")
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
    updated_by: Mapped[str | None] = mapped_column(String(64), nullable=True)


class LabAsset(Base):
    """An image/diagram uploaded with a lab document (admin panel), stored in the DB.

    Served back at GET /api/assets/{lab_id}/{filename} so uploaded Markdown labs
    render their images without needing a writable folder on the server.
    """

    __tablename__ = "lab_assets"
    __table_args__ = (UniqueConstraint("lab_id", "filename", name="uq_lab_asset"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ast"))
    lab_id: Mapped[str] = mapped_column(String(128), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(64), default="application/octet-stream")
    data: Mapped[bytes] = mapped_column(LargeBinary)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
