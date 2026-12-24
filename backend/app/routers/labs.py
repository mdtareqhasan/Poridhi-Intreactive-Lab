"""Lab grid, details and spec endpoints (§10.3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..auth import current_user
from ..content.loader import SpecError
from ..db import get_db
from ..models import User
from ..services import catalog

router = APIRouter(prefix="/api", tags=["labs"])


@router.get("/lab-groups")
def list_groups(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    return {"groups": catalog.group_listing(db)}


@router.get("/lab-groups/{group}/{module}")
def get_module(group: str, module: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    for entry in catalog.group_listing(db):
        if entry["group"] == group and entry["module"] == module:
            return entry
    raise HTTPException(status_code=404, detail="module not found")


@router.get("/labs/{lab_id}")
def get_lab(lab_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    for entry in catalog.group_listing(db):
        for lab in entry["labs"]:
            if lab["id"] == lab_id:
                return lab
    raise HTTPException(status_code=404, detail="lab not found")


@router.get("/labs/{lab_id}/spec")
def get_spec(
    lab_id: str,
    version: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    try:
        spec = catalog.resolve_spec(lab_id, version)
    except (FileNotFoundError, SpecError):
        raise HTTPException(status_code=404, detail="lab spec not found")
    return spec.model_dump()
