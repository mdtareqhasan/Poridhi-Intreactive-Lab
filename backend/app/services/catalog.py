"""Lab catalogue: content/ specs + published versions + DB rows (§4.1, §10.2)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..content.loader import discover_lab_dirs, load_spec
from ..content.schema import LabSpec
from ..models import Lab, LabDocument, LabModule, LabVersion


# Specs are immutable-once-published content; cache parsed YAML keyed by (mtime, size)
# so listing 50+ labs does not re-parse every file on every request (was O(n^2) and
# made /lab-groups take tens of seconds, leaving the grid visibly empty).
_SPEC_CACHE: dict[Path, tuple[int, int, LabSpec]] = {}

# The grid is hit on every page load and used to re-parse all ~58 lab documents per
# request (≈2.5 s of CPU here, worse on a 1-vCPU VPS). Invalidate on any document write
# via `invalidate_listing()` and keep the cache short-lived for out-of-band edits.
_LISTING_CACHE: dict[str, object] = {"key": None, "value": None, "at": 0.0}
_LISTING_TTL_SECONDS = 60.0


def invalidate_listing() -> None:
    _LISTING_CACHE["key"] = None
    _LISTING_CACHE["value"] = None
    _LISTING_CACHE["at"] = 0.0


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
    import time

    from . import documents

    cache_key = _listing_key(db)
    if (
        cache_key is not None
        and _LISTING_CACHE["key"] == cache_key
        and (time.monotonic() - float(_LISTING_CACHE["at"])) < _LISTING_TTL_SECONDS
    ):
        return _LISTING_CACHE["value"]  # type: ignore[return-value]

    labs = db.scalars(select(Lab).order_by(Lab.order_hint)).all()
    documents_map = {
        d.id: d for d in db.scalars(select(LabDocument)).all()
    }
    modules_map = {m.id: m for m in db.scalars(select(LabModule)).all()}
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
        group_key = ("puku-lab-test", lab.module)
        mod = modules_map.get(lab.module)
        mod_title = (mod.title if mod and mod.title else lab.module.replace("-", " ").title())
        entry = groups.setdefault(
            group_key,
            {
                "group": group_key[0],
                "module": lab.module,
                "title": mod_title,
                "order": mod.order_hint if mod else lab.order_hint,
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
                # 0 = not placed yet; the grid sorts placed labs by order, then title.
                "order": lab.order_hint or 0,
                "placed": bool(lab.order_hint),
                "wordmark": (lab.category or "lab").upper()[:12],
            }
        )
    # A module registered from the admin panel has a card even before its first lab.
    for mod in modules_map.values():
        if any(g["module"] == mod.id for g in groups.values()):
            continue
        groups[("puku-lab-test", mod.id)] = {
            "group": "puku-lab-test",
            "module": mod.id,
            "title": mod.title or mod.id.replace("-", " ").title(),
            "order": mod.order_hint,
            "labs": [],
        }
    listing = list(groups.values())
    for group in listing:
        group["labs"].sort(key=lambda item: (item["order"], str(item["title"]).lower()))
    listing.sort(key=lambda g: (g.get("order") or 0, g["module"]))
    _LISTING_CACHE.update({"key": cache_key, "value": listing, "at": time.monotonic()})
    return listing


def _listing_key(db: Session) -> tuple | None:
    """Cheap fingerprint of everything the grid depends on (no YAML parsing)."""
    try:
        lab_rows = db.execute(
            select(Lab.id, Lab.title, Lab.category, Lab.module, Lab.level, Lab.duration_min, Lab.order_hint)
            .order_by(Lab.order_hint)
        ).all()
        doc_rows = db.execute(
            select(LabDocument.id, LabDocument.sha256, LabDocument.status)
        ).all()
        version_rows = db.execute(select(LabVersion.lab_id, LabVersion.version)).all()
        module_rows = db.execute(
            select(LabModule.id, LabModule.title, LabModule.order_hint, LabModule.category)
        ).all()
    except Exception:
        return None
    return (
        tuple(lab_rows),
        tuple(sorted(doc_rows, key=str)),
        tuple(sorted(version_rows, key=str)),
        tuple(sorted(module_rows, key=str)),
    )
