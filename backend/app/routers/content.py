"""Authoring/publishing endpoints (author or admin role) + CI validation helper (§4.4, §10.3).

Lab documents live in the database. The admin panel uploads YAML (paste or file), the
server validates it against `content/schema.py`, and publishing snapshots the exact text
into the immutable spec store as a version.
"""

from __future__ import annotations

import anyio
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import current_user, require_author
from ..content.importer import import_readme, slugify
from ..db import get_db
from ..models import Lab, User
from ..services import catalog, documents
from ..services.documents import DocumentError

router = APIRouter(prefix="/api", tags=["content"])


class PublishIn(BaseModel):
    version: str


class DocumentIn(BaseModel):
    yaml: str = Field(min_length=1, description="full lab.yaml text")
    order: int | None = Field(default=None, ge=0, le=100000, description="position in the module catalogue")


class ModuleIn(BaseModel):
    name: str = Field(min_length=1, max_length=64, description="module name or slug")
    title: str | None = Field(default=None, max_length=255)
    category: str | None = Field(default=None, max_length=64)
    order: int | None = Field(default=None, ge=0, le=100000)


class ModuleOrderIn(BaseModel):
    order: int = Field(ge=0, le=100000)


class LabOrderIn(BaseModel):
    order: int = Field(ge=0, le=100000)


class ModuleUpdateIn(BaseModel):
    """Rename / recategorise / reorder a module."""

    title: str | None = Field(default=None, max_length=255)
    category: str | None = Field(default=None, max_length=64)
    order: int | None = Field(default=None, ge=0, le=100000)


class LabMetaIn(BaseModel):
    """Catalogue metadata for a lab (steps/blocks stay in its YAML)."""

    title: str | None = Field(default=None, max_length=255)
    category: str | None = Field(default=None, max_length=64)
    module: str | None = Field(default=None, max_length=64)
    level: str | None = Field(default=None, max_length=32)
    durationMin: int | None = Field(default=None, ge=1, le=480)
    order: int | None = Field(default=None, ge=0, le=100000)


class GitHubImportIn(BaseModel):
    """Import lab documents from a GitHub repository or folder."""

    url: str = Field(min_length=3, max_length=500, description="repo URL, owner/repo, or /tree/<branch>/<folder>")
    ref: str | None = Field(default=None, max_length=120, description="branch or tag (default: repo default)")
    folder: str | None = Field(default=None, max_length=400, description="only import under this path")
    category: str = Field(default="linux", max_length=64)
    module: str | None = Field(default=None, max_length=64, description="module slug for imported .md labs")
    profile: str = Field(default="linux-basic", max_length=64)
    level: str | None = Field(default=None, max_length=32)
    durationMin: int | None = Field(default=None, ge=1, le=480)
    title: str | None = Field(default=None, max_length=255)
    order: int | None = Field(default=None, ge=0, le=100000)
    dryRun: bool = Field(default=False, description="list what would be imported without saving anything")
    limit: int | None = Field(default=None, ge=1, le=200, description="import at most this many labs")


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
    lab_row = db.get(Lab, lab_id)
    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "sha256": doc.sha256,
        "yaml": doc.yaml_text,
        "order": lab_row.order_hint if lab_row else 0,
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
        doc = documents.save_document(db, lab_id, body.yaml, user.id, order=body.order)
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


@router.post("/admin/github/import")
async def import_from_github(
    body: GitHubImportIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_author),
) -> dict:
    """Pull lab documents straight out of a GitHub repo (or one folder of it).

    Each `lab.yaml` becomes a draft document exactly as written; each `.md`/README
    is converted by the same importer as a manual upload. Images the documents
    reference are downloaded and stored as lab assets, and the references are
    rewritten to `/api/assets/<lab>/<file>` so the guide renders them.

    `dryRun: true` reports what would be imported without writing anything.
    """
    from ..config import settings
    from ..content.github_import import GitHubImportError, import_from_github as run_import

    def _run() -> dict:
        return run_import(
            db,
            url=body.url,
            ref=body.ref,
            folder=body.folder,
            category=body.category,
            module=body.module,
            profile=body.profile,
            level=body.level,
            duration_min=body.durationMin,
            title=body.title,
            order=body.order,
            dry_run=body.dryRun,
            limit=body.limit,
            user_id=user.id,
            token=settings.github_token,
        )
    # The importer blocks on HTTP (archive download, image fetches) and DB writes and
    # can take a minute; running it in a worker thread keeps the event loop free.
    try:
        return await anyio.to_thread.run_sync(_run)
    except GitHubImportError as exc:
        status = 404 if "(404)" in str(exc) else 422
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.get("/admin/modules")
def admin_list_modules(db: Session = Depends(get_db), user: User = Depends(require_author)) -> dict:
    """Modules in the catalogue, including empty ones authored in the panel."""
    return {"modules": documents.list_modules(db)}


@router.post("/admin/modules", status_code=201)
def admin_create_module(
    body: ModuleIn, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    """Open a new module (the "new module" option when uploading a lab)."""
    row = documents.ensure_module(
        db, body.name, title=body.title or body.name, category=body.category, order=body.order
    )
    return {
        "id": row.id,
        "title": row.title,
        "category": row.category,
        "order": row.order_hint,
    }


@router.put("/admin/modules/{module_id}/order")
def admin_module_order(
    module_id: str, body: ModuleOrderIn, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    row = documents.set_module_order(db, module_id, body.order)
    return {"id": row.id, "order": row.order_hint}


@router.put("/admin/modules/{module_id}")
def admin_update_module(
    module_id: str, body: ModuleUpdateIn, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    """Edit a module: rename it, move it to another category, change its position."""
    try:
        row = documents.update_module(
            db, module_id, title=body.title, category=body.category, order=body.order
        )
    except DocumentError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": row.id,
        "title": row.title,
        "category": row.category,
        "order": row.order_hint,
    }


@router.delete("/admin/modules/{module_id}")
def admin_delete_module(
    module_id: str,
    cascade: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(require_author),
) -> dict:
    """Drop a module. `?cascade=true` also deletes the labs inside it, so it does not
    reappear from the seeded content on the next start."""
    if not documents.delete_module(db, module_id, cascade=cascade):
        raise HTTPException(status_code=404, detail="module not found")
    return {"deleted": module_id, "cascade": cascade}


@router.put("/admin/labs/{lab_id}/order")
def admin_lab_order(
    lab_id: str, body: LabOrderIn, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    """Move a lab inside its module without re-uploading the document."""
    row = db.get(Lab, lab_id)
    if row is None:
        raise HTTPException(status_code=404, detail="lab not found")
    row.order_hint = body.order
    db.commit()
    catalog.invalidate_listing()
    return {"id": lab_id, "order": row.order_hint}


@router.put("/admin/labs/{lab_id}/meta")
def admin_lab_meta(
    lab_id: str, body: LabMetaIn, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    """Edit a lab's catalogue metadata (title, category, module, level, duration, order)."""
    try:
        return documents.update_lab_meta(
            db,
            lab_id,
            title=body.title,
            category=body.category,
            module=body.module,
            level=body.level,
            duration_min=body.durationMin,
            order=body.order,
        )
    except DocumentError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/admin/profiles")
def admin_profiles(_user: User = Depends(require_author)) -> dict:
    """Environment profiles an uploaded lab may declare (server-side registry, §7.2)."""
    from ..services.profiles import PROFILES

    return {
        "profiles": [
            {"id": p.id, "label": p.display_label}
            for p in PROFILES.values()
            if p.approved
        ]
    }


@router.post("/admin/labs/import-markdown")
async def import_markdown(
    file: UploadFile = File(..., description="the lab .md document"),
    images: list[UploadFile] = File(default=[], description="image/diagram files the .md references"),
    labId: str | None = Form(default=None),
    category: str = Form(default="linux"),
    module: str | None = Form(default=None),
    profile: str = Form(default="linux-basic"),
    level: str | None = Form(default=None),
    durationMin: int | None = Form(default=None),
    order: int | None = Form(default=None),
    title: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(require_author),
) -> dict:
    """Upload a .md lab (+ its images/diagrams folder): convert to a draft spec, store the
    assets, rewrite image references to /api/assets/… and save as one draft document.
    The admin then reviews the generated YAML, wires checks if needed, and publishes."""
    from pathlib import Path
    from urllib.parse import quote, unquote

    import yaml

    filename = file.filename or ""
    if Path(filename).suffix.lower() not in {".md", ".markdown"}:
        raise HTTPException(status_code=422, detail="document must be a .md file")
    try:
        md_text = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=422, detail="document must be UTF-8 text") from None
    if not md_text.strip():
        raise HTTPException(status_code=422, detail="document is empty")

    spec = import_readme(
        md_text,
        lab_id=slugify(labId) if labId else slugify(Path(filename).stem),
        category=slugify(category),
        module=module or None,
        profile=profile or "linux-basic",
    )
    if not labId:
        stem = Path(filename).stem.lower()
        stem_slug = slugify(stem)
        if stem in {"readme", ""} or stem_slug == "readme":
            stem_slug = slugify(spec["lab"]["title"])
        spec["lab"]["id"] = stem_slug
    lab_id = spec["lab"]["id"]
    if title and title.strip():
        spec["lab"]["title"] = title.strip()
    if level in {"beginner", "intermediate", "advanced"}:
        spec["lab"]["level"] = level
    if durationMin is not None:
        spec["lab"]["durationMin"] = max(1, min(durationMin, 480))

    warnings: list[str] = []
    uploaded: dict[str, tuple[str, str, bytes]] = {}
    for upload in images:
        data = await upload.read()
        stored = documents.safe_asset_filename(upload.filename or "")
        if not stored:
            continue
        key = stored.lower()
        if key in uploaded:
            warnings.append(f"duplicate image {stored!r} ignored (first upload kept)")
            continue
        uploaded[key] = (stored, upload.content_type or "application/octet-stream", data)

    referenced: set[str] = set()
    for step in spec["steps"]:
        for block in step["blocks"]:
            image = block.get("image")
            if not image or image.startswith(("http://", "https://", "data:", "/labs/", "/api/assets/")):
                continue
            ref_name = unquote(image.replace("\\", "/")).rsplit("/", 1)[-1]
            hit = uploaded.get(ref_name.lower())
            if hit:
                referenced.add(hit[0].lower())
                block["image"] = f"/api/assets/{lab_id}/{quote(hit[0])}"
            else:
                warnings.append(
                    f"step {step['id']}: image {image!r} was not uploaded "
                    "(attach it from the images/diagrams folder)"
                )

    try:
        doc = documents.save_document(
            db, lab_id, yaml.safe_dump(spec, sort_keys=False, allow_unicode=True), user.id, order=order
        )
        parsed = documents.parse_spec(doc.yaml_text)
    except DocumentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    stored_names: list[str] = []
    for stored, content_type, data in uploaded.values():
        try:
            documents.save_asset(db, lab_id, stored, content_type, data)
            stored_names.append(stored)
        except DocumentError as exc:
            warnings.append(str(exc))
    for key in uploaded:
        if key not in referenced:
            warnings.append(f"uploaded image {uploaded[key][0]!r} is not referenced by the document")

    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "steps": len(spec["steps"]),
        "problems": documents.validate_document(parsed),
        "warnings": warnings,
        "assets": stored_names,
    }


@router.post("/admin/labs/{lab_id}/assets")
async def upload_assets(
    lab_id: str,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_author),
) -> dict:
    """Attach image/diagram files to an existing lab document."""
    try:
        documents.get_document(db, lab_id)
    except DocumentError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    stored: list[str] = []
    warnings: list[str] = []
    for upload in files:
        try:
            row = documents.save_asset(
                db, lab_id, upload.filename or "", upload.content_type or "", await upload.read()
            )
            stored.append(row.filename)
        except DocumentError as exc:
            warnings.append(str(exc))
    return {"assets": stored, "warnings": warnings}


@router.get("/admin/labs/{lab_id}/assets")
def list_lab_assets(
    lab_id: str, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    try:
        documents.get_document(db, lab_id)
    except DocumentError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"assets": documents.list_assets(db, lab_id)}


@router.delete("/admin/labs/{lab_id}/assets/{filename:path}")
def delete_lab_asset(
    lab_id: str, filename: str, db: Session = Depends(get_db), user: User = Depends(require_author)
) -> dict:
    if not documents.delete_asset(db, lab_id, filename):
        raise HTTPException(status_code=404, detail="asset not found")
    return {"deleted": filename}


@router.get("/assets/{lab_id}/{filename:path}")
def serve_asset(lab_id: str, filename: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Uploaded lab images. Sign-in required like every lab page; SVG is sandboxed."""
    asset = documents.get_asset(db, lab_id, filename)
    if asset is None:
        raise HTTPException(status_code=404, detail="asset not found")
    return Response(
        content=asset.data,
        media_type=asset.content_type or "application/octet-stream",
        headers={
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/content/schema")
def schema() -> dict:
    from ..content.schema import json_schema

    return json_schema()
