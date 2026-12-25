"""Lab documents stored in the database (§4.4 author flow).

The database is the source of truth for authored labs, so the VPS needs no writable
content directory and no redeploy to change a lab. `content/labs/**` on disk is only
the seed: on startup each missing lab is imported once (and never overwritten, so an
edit made in the admin panel survives restarts).

Rules enforced here:
  * every save is validated against `content/schema.py` (unknown keys rejected);
  * a lab id cannot change once created (the id is the row key and the URL segment);
  * publishing snapshots the exact YAML into the immutable spec store so a running
    session stays pinned to the content it started with (§4.4 version pinning).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..checks import registry
from ..config import settings
from ..content.loader import SpecError, discover_lab_dirs, load_spec, sha256_of
from ..content.schema import LabSpec, validate_spec
from ..models import Lab, LabAsset, LabDocument, LabModule, LabVersion
from .profiles import is_publishable


class DocumentError(Exception):
    """Validation / lifecycle failure shown to the author (maps to HTTP 422/409)."""


def _invalidate_listing() -> None:
    """Any document write makes the cached grid stale; drop it (import cycle-safe)."""
    from . import catalog

    catalog.invalidate_listing()


def slugify_module(name: str) -> str:
    """Module slugs are the URL segment and the lab `module:` value."""
    import re

    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")[:64].strip("-") or "module"


def ensure_module(
    db: Session,
    name: str,
    *,
    title: str | None = None,
    category: str | None = None,
    order: int | None = None,
) -> LabModule:
    """Register a module so it shows on the grid even before it has a published lab."""
    slug = slugify_module(name)
    row = db.get(LabModule, slug)
    if row is None:
        row = LabModule(id=slug, title=(title or name).strip(), category=(category or "").strip())
        db.add(row)
    elif title:
        row.title = title.strip()
    if category:
        row.category = category.strip()
    if order is not None:
        row.order_hint = order
    db.commit()
    db.refresh(row)
    _invalidate_listing()
    return row


def list_modules(db: Session) -> list[dict]:
    rows = db.scalars(select(LabModule).order_by(LabModule.order_hint, LabModule.id)).all()
    counts: dict[str, int] = {}
    for lab in db.scalars(select(Lab)):
        counts[lab.module] = counts.get(lab.module, 0) + 1
    return [
        {
            "id": r.id,
            "title": r.title or r.id.replace("-", " ").title(),
            "category": r.category,
            "order": r.order_hint,
            "labs": counts.get(r.id, 0),
        }
        for r in rows
    ]


def set_module_order(db: Session, module_id: str, order: int) -> LabModule:
    row = db.get(LabModule, slugify_module(module_id))
    if row is None:
        row = LabModule(id=slugify_module(module_id), title=module_id.replace("-", " ").title())
        db.add(row)
    row.order_hint = max(0, int(order))
    db.commit()
    db.refresh(row)
    _invalidate_listing()
    return row


def update_module(
    db: Session,
    module_id: str,
    *,
    title: str | None = None,
    category: str | None = None,
    order: int | None = None,
) -> LabModule:
    """Rename / recategorise / reorder a module. The slug (id) is its identity."""
    row = db.get(LabModule, slugify_module(module_id))
    if row is None:
        raise DocumentError(f"module {module_id!r} not found")
    if title is not None and title.strip():
        row.title = title.strip()
    if category is not None:
        row.category = category.strip()
    if order is not None:
        row.order_hint = max(0, int(order))
    db.commit()
    db.refresh(row)
    _invalidate_listing()
    return row


def update_lab_meta(
    db: Session,
    lab_id: str,
    *,
    title: str | None = None,
    category: str | None = None,
    module: str | None = None,
    level: str | None = None,
    duration_min: int | None = None,
    order: int | None = None,
) -> dict:
    """Edit a lab's catalogue metadata without rewriting its YAML document.

    The YAML stays the source of truth for steps/blocks; this updates the row the
    grid reads (title, category, module, level, duration, position). A module change
    also registers the target module so the card exists.
    """
    row = db.get(Lab, lab_id)
    if row is None:
        raise DocumentError(f"lab {lab_id!r} not found")
    if title is not None and title.strip():
        row.title = title.strip()
    if category is not None and category.strip():
        row.category = category.strip()
    if module is not None and module.strip():
        row.module = slugify_module(module)
        ensure_module(db, row.module, category=row.category or "")
    if level is not None and level.strip() in {"beginner", "intermediate", "advanced"}:
        row.level = level.strip()
    if duration_min is not None:
        row.duration_min = max(1, min(int(duration_min), 480))
    if order is not None:
        row.order_hint = max(0, int(order))
    doc = db.get(LabDocument, lab_id)
    if doc is not None:
        doc.title = row.title
        doc.category = row.category or doc.category
        doc.module = row.module or doc.module
    db.commit()
    db.refresh(row)
    _invalidate_listing()
    return {
        "id": row.id,
        "title": row.title,
        "category": row.category,
        "module": row.module,
        "level": row.level,
        "durationMin": row.duration_min,
        "order": row.order_hint,
    }


def delete_module(db: Session, module_id: str, *, cascade: bool = False) -> bool:
    row = db.get(LabModule, slugify_module(module_id))
    if row is None:
        return False
    slug = row.id
    # Both tables are keyed by the same id: a document carries the slug in `module`,
    # while the Lab row the grid reads keeps it in `module` too.
    module_labs = list(db.scalars(select(LabDocument).where(LabDocument.module == slug)).all())
    if cascade:
        # "Remove module completely": drop the labs that live in it as well, otherwise
        # the module comes straight back on the grid because the seed keeps every
        # content/labs/** document.
        for doc in module_labs:
            db.delete(doc)
            lab_row = db.get(Lab, doc.id)
            if lab_row is not None:
                db.delete(lab_row)
        for lab_row in db.scalars(select(Lab).where(Lab.module == slug)).all():
            db.delete(lab_row)
    db.delete(row)
    db.commit()
    _invalidate_listing()
    return True


def parse_spec(yaml_text: str) -> LabSpec:
    try:
        raw = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        raise DocumentError(f"invalid YAML: {exc}") from exc
    if not isinstance(raw, dict):
        raise DocumentError("lab.yaml must be a YAML mapping")
    try:
        return validate_spec(raw)
    except Exception as exc:  # pydantic ValidationError
        raise DocumentError(str(exc)) from exc


def validate_document(spec: LabSpec) -> list[str]:
    """The same gate the publish endpoint uses (§4.4)."""
    problems: list[str] = []
    if not is_publishable(spec.lab.environment.profile):
        problems.append(f"environment profile {spec.lab.environment.profile!r} is not approved")
    for step in spec.steps:
        for check_id in step.checks:
            if not registry.known(check_id):
                problems.append(f"step {step.id}: check id {check_id!r} is not registered")
        for block in step.blocks:
            if block.type == "diagram" and not (block.exhibit or block.image):
                problems.append(f"step {step.id}: diagram block needs an exhibit or image id")
            if block.type == "image" and not block.alt:
                problems.append(f"step {step.id}: image block needs alt text")
            if block.image and not block.image.startswith(("/", "http://", "https://", "data:")):
                problems.append(
                    f"step {step.id}: image path {block.image!r} must be an absolute URL "
                    "or an uploaded asset (attach the images folder when importing Markdown)"
                )
            if block.type == "quiz":
                if block.id is None:
                    problems.append(f"step {step.id}: quiz block needs an id")
                if block.answer is None:
                    problems.append(f"step {step.id}: quiz block needs an answer index")
    return problems


def _seed_one(db: Session, lab_dir: Path, order: int) -> LabDocument:
    spec = load_spec(lab_dir / "lab.yaml")
    yaml_text = (lab_dir / "lab.yaml").read_text(encoding="utf-8")
    doc = LabDocument(
        id=spec.lab.id,
        title=spec.lab.title,
        category=spec.lab.category,
        module=spec.lab.module,
        yaml_text=yaml_text,
        status="published",
        sha256=sha256_of(yaml_text.encode("utf-8")),
    )
    db.add(doc)
    _upsert_lab_row(db, spec, order)
    return doc


def _upsert_lab_row(db: Session, spec: LabSpec, order: int | None = None) -> Lab:
    row = db.get(Lab, spec.lab.id)
    if row is None:
        row = Lab(id=spec.lab.id, slug=spec.lab.id, title=spec.lab.title, order_hint=order or 0)
        db.add(row)
    row.slug = spec.lab.id
    row.title = spec.lab.title
    row.category = spec.lab.category
    row.module = spec.lab.module
    row.level = spec.lab.level
    row.duration_min = spec.lab.durationMin
    if order is not None:
        row.order_hint = order
    return row


def seed_documents(db: Session) -> int:
    """Import `content/labs/**` into the DB and sync seeded rows with disk.

    Seeded documents (`updated_by is None`) track the files: changed YAML refreshes
    the document, and a lab removed from disk is removed from the catalogue too.
    Panel-authored documents (`updated_by` set) are never overwritten or deleted.
    """
    imported = 0
    discovered: set[str] = set()
    seeded_modules: dict[str, tuple[str, int]] = {}
    for order, lab_dir in enumerate(discover_lab_dirs(settings.content_root)):
        spec = load_spec(lab_dir / "lab.yaml")
        discovered.add(spec.lab.id)
        seeded_modules.setdefault(spec.lab.module, (spec.lab.category, order))
        doc = db.get(LabDocument, spec.lab.id)
        if doc is None:
            _seed_one(db, lab_dir, order)
            imported += 1
        else:
            _upsert_lab_row(db, spec, order)
            if doc.updated_by is None:
                yaml_text = (lab_dir / "lab.yaml").read_text(encoding="utf-8")
                digest = sha256_of(yaml_text.encode("utf-8"))
                if digest != doc.sha256:
                    doc.title = spec.lab.title
                    doc.category = spec.lab.category
                    doc.module = spec.lab.module
                    doc.yaml_text = yaml_text
                    doc.sha256 = digest
    # Remove seeded labs that no longer exist on disk (e.g. retired from the catalogue).
    for doc in db.scalars(select(LabDocument).where(LabDocument.updated_by.is_(None))).all():
        if doc.id not in discovered:
            row = db.get(Lab, doc.id)
            if row is not None:
                db.delete(row)
            db.delete(doc)
    db.flush()
    # Every module the seeded content still uses needs a registry row: the admin panel
    # lists `lab_modules`, so a module with labs but no row is invisible there and its
    # title/order cannot be edited. A module the author deleted on purpose stays gone
    # (its labs are gone too, so it is no longer "live").
    live_modules = {
        lab.module for lab in db.scalars(select(Lab).where(Lab.id.in_(discovered))).all()
    } if discovered else set()
    for slug, (category, order) in sorted(seeded_modules.items(), key=lambda item: item[1][1]):
        if slug in live_modules and db.get(LabModule, slug) is None:
            db.add(
                LabModule(
                    id=slug,
                    title=slug.replace("-", " ").title(),
                    category=category,
                    order_hint=order,
                )
            )
    _reconcile_status(db)
    db.commit()
    _invalidate_listing()
    return imported


def list_documents(db: Session) -> list[dict]:
    docs = db.scalars(select(LabDocument).order_by(LabDocument.module, LabDocument.title)).all()
    orders = {row.id: row.order_hint for row in db.scalars(select(Lab)).all()}
    docs.sort(key=lambda d: (orders.get(d.id, 0), d.module, d.title))
    versions = {
        (row.lab_id, row.version) for row in db.scalars(select(LabVersion)).all()
    }
    out = []
    for doc in docs:
        latest = latest_published(db, doc.id)
        out.append(
            {
                "id": doc.id,
                "title": doc.title,
                "category": doc.category,
                "module": doc.module,
                "status": doc.status,
                "sha256": doc.sha256,
                "updatedAt": doc.updated_at.isoformat() if doc.updated_at else None,
                "updatedBy": doc.updated_by,
                "order": orders.get(doc.id, 0),
                "latestVersion": latest,
                "publishedVersion": latest in {v for (lab_id, v) in versions if lab_id == doc.id},
            }
        )
    return out


def get_document(db: Session, lab_id: str) -> LabDocument:
    doc = db.get(LabDocument, lab_id)
    if doc is None:
        raise DocumentError(f"document {lab_id!r} not found")
    return doc


def latest_published(db: Session, lab_id: str) -> str | None:
    row = db.scalars(
        select(LabVersion)
        .where(LabVersion.lab_id == lab_id)
        .order_by(LabVersion.published_at.desc())
    ).first()
    return row.version if row else None


def _published_digests(db: Session) -> dict[str, set[str]]:
    """lab_id → sha256 of every version snapshot published for it."""
    out: dict[str, set[str]] = {}
    for row in db.scalars(select(LabVersion)).all():
        out.setdefault(row.lab_id, set()).add(row.sha256)
    return out


def _reconcile_status(db: Session) -> None:
    """Make `status` agree with the published snapshots.

    Older builds demoted a lab to draft on every save, so a lab whose text still equals
    its published version could sit in the panel as "draft" while students were running
    the published one. The status is derived from the snapshots, never the other way.
    """
    for lab_id, digests in _published_digests(db).items():
        doc = db.get(LabDocument, lab_id)
        if doc is not None:
            doc.status = "published" if doc.sha256 in digests else "draft"


def save_document(
    db: Session, lab_id: str, yaml_text: str, user_id: str | None, order: int | None = None
) -> LabDocument:
    """Create or update a draft. The lab id is the identity — a mismatched id is refused."""
    spec = parse_spec(yaml_text)
    if spec.lab.id != lab_id:
        raise DocumentError(
            f"lab.id {spec.lab.id!r} must match the document id {lab_id!r}"
        )
    doc = db.get(LabDocument, lab_id)
    if doc is None:
        doc = LabDocument(id=lab_id, yaml_text=yaml_text)
        db.add(doc)
    doc.title = spec.lab.title
    doc.category = spec.lab.category
    doc.module = spec.lab.module
    doc.yaml_text = yaml_text
    digest = sha256_of(yaml_text.encode("utf-8"))
    doc.sha256 = digest
    # Saving always resets the status to draft, which silently unpublished a lab whose
    # content had not changed at all (re-import, order/meta round-trip, re-upload of the
    # same YAML). It only becomes a draft again when the text really differs from the
    # newest published snapshot.
    latest = db.scalars(
        select(LabVersion)
        .where(LabVersion.lab_id == lab_id)
        .order_by(LabVersion.published_at.desc())
    ).first()
    doc.status = "published" if latest is not None and latest.sha256 == digest else "draft"
    doc.updated_at = datetime.now(timezone.utc)
    doc.updated_by = user_id
    _upsert_lab_row(db, spec, order)
    # A lab always implies its module exists, so the grid never loses a module just
    # because its registry row was deleted.
    ensure_module(db, spec.lab.module, category=spec.lab.category)
    db.commit()
    db.refresh(doc)
    _invalidate_listing()
    return doc


def delete_document(db: Session, lab_id: str) -> None:
    doc = db.get(LabDocument, lab_id)
    if doc is None:
        raise DocumentError(f"document {lab_id!r} not found")
    db.delete(doc)
    db.commit()
    _invalidate_listing()


def publish_document(db: Session, doc: LabDocument, version: str, user_id: str | None) -> LabVersion:
    """Validate, snapshot to the immutable store, record the version (§4.4)."""
    spec = parse_spec(doc.yaml_text)
    problems = validate_document(spec)
    for step in spec.steps:
        for block in step.blocks:
            if block.image and block.image.startswith("/api/assets/"):
                parts = block.image.split("/", 4)
                filename = parts[-1] if len(parts) == 5 else ""
                from urllib.parse import unquote

                if len(parts) != 5 or get_asset(db, doc.id, unquote(filename)) is None:
                    problems.append(
                        f"step {step.id}: uploaded image {block.image!r} is missing "
                        "(attach it in the admin panel before publishing)"
                    )
    if problems:
        raise DocumentError("publish blocked: " + "; ".join(problems))

    exists = db.scalar(
        select(LabVersion).where(LabVersion.lab_id == doc.id, LabVersion.version == version)
    )
    if exists is not None:
        raise DocumentError(f"version {version} already published for {doc.id}")

    dest_root = settings.spec_store / doc.id / version
    dest_root.mkdir(parents=True, exist_ok=True)
    (dest_root / "lab.yaml").write_text(doc.yaml_text, encoding="utf-8")
    (settings.spec_store / doc.id / f"{version}.json").write_text(
        json.dumps(
            {
                "labId": doc.id,
                "version": version,
                "files": {"lab.yaml": sha256_of(doc.yaml_text.encode("utf-8"))},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    digest = sha256_of(doc.yaml_text.encode("utf-8"))
    row = LabVersion(
        lab_id=doc.id,
        version=version,
        spec_path=str(dest_root / "lab.yaml"),
        sha256=digest,
        published_at=datetime.now(timezone.utc),
        published_by=user_id,
    )
    db.add(row)
    doc.status = "published"
    db.commit()
    _invalidate_listing()
    return row


def document_spec(db: Session, lab_id: str, version: str | None = None) -> LabSpec:
    """Resolve a spec: `?v=` reads the immutable snapshot, otherwise the stored document."""
    if version:
        path = settings.spec_store / lab_id / version / "lab.yaml"
        if not path.exists():
            raise SpecError(f"version {version} of {lab_id} is not published")
        return load_spec(path)
    doc = db.get(LabDocument, lab_id)
    if doc is None:
        raise SpecError(f"lab {lab_id!r} has no stored document")
    return parse_spec(doc.yaml_text)


# --- uploaded images/diagrams (admin panel attachments) ---

ALLOWED_ASSET_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
MAX_ASSET_BYTES = 10 * 1024 * 1024


def safe_asset_filename(filename: str) -> str:
    """Basename only — a client-supplied folder path must never escape storage."""
    name = Path(filename.replace("\\", "/")).name.strip()
    return name


def save_asset(db: Session, lab_id: str, filename: str, content_type: str, data: bytes) -> LabAsset:
    name = safe_asset_filename(filename)
    if not name:
        raise DocumentError("asset needs a filename")
    if Path(name).suffix.lower() not in ALLOWED_ASSET_EXTENSIONS:
        raise DocumentError(f"unsupported image type for {name!r} (png, jpg, gif, webp, svg only)")
    if len(data) == 0:
        raise DocumentError(f"asset {name!r} is empty")
    if len(data) > MAX_ASSET_BYTES:
        raise DocumentError(f"asset {name!r} exceeds the 10 MB limit")
    row = db.scalar(select(LabAsset).where(LabAsset.lab_id == lab_id, LabAsset.filename == name))
    if row is None:
        row = LabAsset(lab_id=lab_id, filename=name, content_type=content_type, data=data)
        db.add(row)
    else:
        row.content_type = content_type or row.content_type
        row.data = data
        row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return row


def list_assets(db: Session, lab_id: str) -> list[dict]:
    rows = db.scalars(
        select(LabAsset).where(LabAsset.lab_id == lab_id).order_by(LabAsset.filename)
    ).all()
    return [
        {"filename": r.filename, "contentType": r.content_type, "url": f"/api/assets/{lab_id}/{r.filename}"}
        for r in rows
    ]


def get_asset(db: Session, lab_id: str, filename: str) -> LabAsset | None:
    return db.scalar(
        select(LabAsset).where(LabAsset.lab_id == lab_id, LabAsset.filename == safe_asset_filename(filename))
    )


def delete_asset(db: Session, lab_id: str, filename: str) -> bool:
    row = get_asset(db, lab_id, filename)
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True