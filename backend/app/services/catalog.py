"""Lab catalogue: content/ specs + published versions + DB rows (§4.1, §10.2)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..content.loader import discover_lab_dirs, load_spec
from ..content.schema import LabSpec
from ..models import Lab, LabDocument, LabVersion


# Specs are immutable-once-published content; cache parsed YAML keyed by (mtime, size)
# so listing 50+ labs does not re-parse every file on every request (was O(n^2) and
# made /lab-groups take tens of seconds, leaving the grid visibly empty).
_SPEC_CACHE: dict[Path, tuple[int, int, LabSpec]] = {}


def _load_cached(path: Path) -> LabSpec:
    st = path.stat()
    key = (st.st_mtime_ns, st.st_size)
    hit = _SPEC_CACHE.get(path)
    if hit and hit[0] == key[0] and hit[1] == key[1]:
        return hit[2]
    spec = load_spec(path)
    _SPEC_CACHE[path] = (key[0], key[1], spec)
    return spec


def seed_from_content(db: Session) -> None:
    """Import `content/labs/**` into the DB once, then keep the catalogue rows in sync.

    The database is the source of truth after seeding: a lab edited in the admin panel
    is never overwritten by the seed on the next start.
    """
    from . import documents

    documents.seed_documents(db)


def lab_dirs() -> dict[str, Path]:
    dirs: dict[str, Path] = {}
    for lab_dir in discover_lab_dirs(settings.content_root):
        spec = _load_cached(lab_dir / "lab.yaml")
        dirs[spec.lab.id] = lab_dir
    return dirs


def resolve_spec(lab_id: str, version: str | None) -> LabSpec:
    """`?v=` pins a published version; default = the document stored in the database."""
    from ..db import SessionLocal
    from ..content.loader import SpecError
    from . import documents

    db = SessionLocal()
    try:
        try:
            return documents.document_spec(db, lab_id, version)
        except (SpecError, documents.DocumentError) as exc:
            raise FileNotFoundError(lab_id) from exc
    finally:
        db.close()


def latest_version(db: Session, lab_id: str) -> str | None:
    row = db.scalars(
        select(LabVersion).where(LabVersion.lab_id == lab_id).order_by(LabVersion.published_at.desc())
    ).first()
    return row.version if row else None


def group_listing(db: Session) -> list[dict]:
    """Grid data for the module page (S5): labs grouped by {group, module}."""
    from . import documents

    labs = db.scalars(select(Lab).order_by(Lab.order_hint)).all()
    documents_map = {
        d.id: d for d in db.scalars(select(LabDocument)).all()
    }
    groups: dict[tuple[str, str], dict] = {}
    for lab in labs:
        doc = documents_map.get(lab.id)
        if doc is not None:
            try:
                spec = documents.parse_spec(doc.yaml_text)
            except documents.DocumentError:
                continue
        else:
            try:
                spec = resolve_spec(lab.id, None)
            except FileNotFoundError:
                continue
        published = latest_version(db, lab.id)
        key = ("puku-lab-test", lab.module)
        entry = groups.setdefault(
            key,
            {
                "group": key[0],
                "module": lab.module,
                "title": lab.module.replace("-", " ").title(),
                "labs": [],
            },
        )
        entry["labs"].append(
            {
                "id": lab.id,
                "title": lab.title,
                "category": lab.category,
                "module": lab.module,
                "level": lab.level,
                "durationMin": lab.duration_min,
                "steps": len(spec.steps),
                "checks": [c for s in spec.steps for c in s.checks],
                "latestVersion": published,
                "published": doc.status == "published" if doc is not None else bool(published),
                "order": lab.order_hint,
                "wordmark": (lab.category or "lab").upper()[:12],
            }
        )
    return list(groups.values())
