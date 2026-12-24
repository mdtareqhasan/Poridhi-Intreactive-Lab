from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.checks import registry
from app.config import settings
from app.content.loader import discover_lab_dirs, load_spec
from app.content.schema import json_schema, validate_spec
from app.routers.content import validate_lab_dir

CONTENT = settings.content_root


def test_content_root_has_the_mvp_lab():
    ids = [load_spec(d / "lab.yaml").lab.id for d in discover_lab_dirs(CONTENT)]
    assert "linux-files-and-directories" in ids


def test_spec_schema_rejects_unknown_environment_field():
    raw = {
        "specVersion": 1,
        "lab": {
            "id": "demo-lab",
            "title": "Demo",
            "category": "linux",
            "module": "demo",
            "level": "beginner",
            "durationMin": 30,
            "environment": {"profile": "linux-basic", "image": "ubuntu:22.04"},
            "objectives": ["one"],
        },
        "steps": [],
    }
    with pytest.raises(ValidationError):
        validate_spec(raw)


def test_spec_schema_rejects_bad_slug_and_slide():
    raw = {
        "specVersion": 1,
        "lab": {
            "id": "Demo Lab!",
            "title": "Demo",
            "category": "linux",
            "module": "demo",
            "level": "beginner",
            "durationMin": 30,
            "environment": {"profile": "linux-basic"},
            "objectives": ["one"],
        },
        "steps": [],
    }
    with pytest.raises(ValidationError):
        validate_spec(raw)


def test_spec_schema_is_exportable_json_schema():
    schema = json_schema()
    assert "properties" in schema
    json.dumps(schema)


def test_category_is_an_open_slug_not_an_enum():
    spec_schema = json_schema()
    category_schema = spec_schema["$defs"]["LabMeta"]["properties"]["category"]
    assert "enum" not in category_schema


def test_mvp_lab_references_only_registered_checks():
    lab_dir = next(d for d in discover_lab_dirs(CONTENT) if d.name == "linux-files-and-directories")
    spec = load_spec(lab_dir / "lab.yaml")
    check_ids = [c for step in spec.steps for c in step.checks]
    assert check_ids, "MVP lab must reference checks"
    for check_id in check_ids:
        assert registry.known(check_id), f"{check_id} is not registered"


def test_mvp_lab_passes_the_publish_validation():
    lab_dir = next(d for d in discover_lab_dirs(CONTENT) if d.name == "linux-files-and-directories")
    assert validate_lab_dir(lab_dir) == []


def test_unknown_check_id_blocks_publish(tmp_path: Path):
    lab_dir = tmp_path / "lab"
    lab_dir.mkdir()
    (lab_dir / "lab.yaml").write_text(
        """
specVersion: 1
lab:
  id: broken-lab
  title: Broken
  category: linux
  module: demo
  level: beginner
  durationMin: 10
  environment: { profile: linux-basic }
  objectives: ["x"]
steps:
  - id: step-1
    title: Step 1
    checks: [not-a-real-check]
    blocks: []
""",
        encoding="utf-8",
    )
    problems = validate_lab_dir(lab_dir)
    assert any("not-a-real-check" in p for p in problems)


def test_second_category_fixture_spec_is_valid():
    """The core is technology-independent: a fictional category needs no schema change (§0B.7)."""
    raw = {
        "specVersion": 1,
        "lab": {
            "id": "packet-journey",
            "title": "Networking Fundamentals — Follow a Packet",
            "category": "networking",
            "module": "networking-basics",
            "level": "beginner",
            "durationMin": 40,
            "environment": {"profile": "net-basic"},
            "objectives": ["Trace a packet"],
        },
        "steps": [
            {
                "id": "step-1",
                "title": "Step 1: Ping",
                "checks": [],
                "blocks": [
                    {"type": "text", "md": "Ping a host."},
                    {"type": "command", "lang": "bash", "code": "ping -c 1 10.0.0.1"},
                    {"type": "quiz", "id": "quiz-icmp", "question": "What protocol?", "options": ["ICMP", "UDP"], "answer": 0},
                ],
            }
        ],
    }
    spec = validate_spec(raw)
    assert spec.lab.category == "networking"
    assert spec.lab.environment.profile == "net-basic"
