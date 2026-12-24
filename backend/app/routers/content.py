"""Authoring/publishing endpoints (author or admin role) + CI validation helper (§4.4, §10.3).

Lab documents live in the database. The admin panel uploads YAML (paste or file), the
server validates it against `content/schema.py`, and publishing snapshots the exact text
into the immutable spec store as a version.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import current_user, require_author
from ..db import get_db
from ..models import User
from ..services import catalog, documents
from ..services.documents import DocumentError

router = APIRouter(prefix="/api", tags=["content"])


class PublishIn(BaseModel):
    version: str


class DocumentIn(BaseModel):
    yaml: str = Field(min_length=1, description="full lab.yaml text")


def validate_lab_dir(lab_dir) -> list[str]:
    """CI gate over a directory on disk (schema + check ids + profile + exhibit/text)."""
    from ..content.loader import SpecError, load_spec

    problems: list[str] = []
    try:
        spec = load_spec(lab_dir / "lab.yaml")
    except SpecError as exc:
        return [str(exc)]
    return documents.validate_document(spec)


@router.get("/admin/labs")
def admin_list_labs(
    db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    return {"labs": documents.list_documents(db)}


@router.get("/admin/labs/{lab_id}")
def admin_get_lab(
    lab_id: str, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    try:
        doc = documents.get_document(db, lab_id)
    except DocumentError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "sha256": doc.sha256,
        "yaml": doc.yaml_text,
        "latestVersion": documents.latest_published(db, lab_id),
    }


@router.put("/admin/labs/{lab_id}")
def admin_put_lab(
    lab_id: str,
    body: DocumentIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_author),
) -> dict:
    """Upload or paste a lab spec: stored in the database and validated immediately."""
    try:
        doc = documents.save_document(db, lab_id, body.yaml, user.id)
        spec = documents.parse_spec(doc.yaml_text)
    except DocumentError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "sha256": doc.sha256,
        "problems": documents.validate_document(spec),
    }


@router.delete("/admin/labs/{lab_id}")
def admin_delete_lab(
    lab_id: str, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    try:
        documents.delete_document(db, lab_id)
    except DocumentError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"deleted": lab_id}


@router.post("/admin/labs/{lab_id}/publish")
def publish(
    lab_id: str,
    body: PublishIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_author),
) -> dict:
    try:
        doc = documents.get_document(db, lab_id)
        row = documents.publish_document(db, doc, body.version, user.id)
    except DocumentError as exc:
        message = str(exc)
        if "not found" in message:
            status = 404
        elif "already published" in message:
            status = 409
        else:
            status = 422
        raise HTTPException(status_code=status, detail=message)
    return {"labId": lab_id, "version": row.version, "sha256": row.sha256}


@router.get("/admin/labs/{lab_id}/validate")
def validate(lab_id: str, user: User = Depends(current_user)) -> dict:
    from ..db import SessionLocal

    db = SessionLocal()
    try:
        try:
            spec = documents.document_spec(db, lab_id)
        except Exception:
            raise HTTPException(status_code=404, detail="lab not found")
    finally:
        db.close()
    problems = documents.validate_document(spec)
    return {"labId": lab_id, "ok": not problems, "problems": problems}


@router.get("/content/schema")
def schema() -> dict:
    from ..content.schema import json_schema

    return json_schema()
