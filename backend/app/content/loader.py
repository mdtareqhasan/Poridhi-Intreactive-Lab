"""Load and validate lab specs from `content/` (§4.1) and from the immutable spec store."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import yaml

from .schema import LabSpec, validate_spec


class SpecError(Exception):
    pass


def canonical_lab_dir(lab_id: str, root: Path) -> Path:
    """Path traversal guard: the resolved directory must stay inside `root` (§9.2)."""
    if "/" in lab_id or "\\" in lab_id or lab_id in {"", ".", ".."}:
        raise SpecError(f"invalid lab id: {lab_id!r}")
    root_resolved = root.resolve()
    candidate = (root_resolved / lab_id).resolve()
    if root_resolved not in candidate.parents and candidate != root_resolved:
        raise SpecError("spec path escapes the content root")
    return candidate


def discover_lab_dirs(content_root: Path) -> list[Path]:
    """`content/labs/<category>/<lab-id>/lab.yaml` — category folders are open-ended (§0B.1)."""
    labs_root = content_root / "labs"
    if not labs_root.exists():
        return []
    return sorted(p.parent for p in labs_root.glob("*/*/lab.yaml"))


def read_spec_file(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise SpecError(f"{path} does not contain a YAML mapping")
    return data


def load_spec(path: Path) -> LabSpec:
    return validate_spec(read_spec_file(path))


def load_all(content_root: Path) -> list[tuple[Path, LabSpec]]:
    out: list[tuple[Path, LabSpec]] = []
    for lab_dir in discover_lab_dirs(content_root):
        out.append((lab_dir, load_spec(lab_dir / "lab.yaml")))
    return out


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot_to_store(source_dir: Path, store_root: Path, lab_id: str, version: str) -> Path:
    """Publish = immutable copy of the lab directory under `<store>/<lab>/<version>/`."""
    dest_root = store_root / lab_id / version
    if dest_root.exists():
        raise SpecError(f"version {version} already published for {lab_id}")
    dest_root.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_dir, dest_root)
    manifest = {
        "labId": lab_id,
        "version": version,
        "files": {
            str(p.relative_to(dest_root)).replace("\\", "/"): sha256_of(p.read_bytes())
            for p in sorted(dest_root.rglob("*"))
            if p.is_file()
        },
    }
    (store_root / lab_id / f"{version}.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return dest_root


def read_stored_spec(store_root: Path, lab_id: str, version: str) -> LabSpec:
    path = store_root / lab_id / version / "lab.yaml"
    if not path.exists():
        raise SpecError(f"version {version} of {lab_id} is not published")
    return load_spec(path)


def list_versions(store_root: Path, lab_id: str) -> list[str]:
    lab_store = store_root / lab_id
    if not lab_store.exists():
        return []
    return sorted(p.stem for p in lab_store.glob("*.json"))
