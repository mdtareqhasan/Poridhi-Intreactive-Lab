"""Lab spec schema — single source of truth (§4.2). Technology-independent core.

`category` and `module` are open slugs, validated by pattern only (§0B.1). The spec may
declare execution requirements *only* as `environment.profile`, an id from the server-side
profile registry (§0B.4); an image name in trusted content would be both a coupling and a
security hole, so there is no field for it.
"""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

BLOCK_TYPES = {
    "heading",
    "text",
    "list",
    "command",
    "code",
    "output",
    "diagram",
    "image",
    "callout",
    "table",
    "quiz",
    "checkCard",
}


class EnvironmentRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: str

    @field_validator("profile")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not SLUG.match(v):
            raise ValueError(f"invalid profile id: {v!r}")
        return v


class LabMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    title: str
    category: str
    module: str
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    durationMin: int = Field(ge=1, le=480)
    environment: EnvironmentRef
    objectives: list[str] = Field(min_length=1)

    @field_validator("id", "category", "module")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not SLUG.match(v):
            raise ValueError(f"invalid slug: {v!r}")
        return v


class Block(BaseModel):
    """Blocks are intentionally open-shaped: only `type` is required (§4.3)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    type: str
    id: str | None = None
    level: int | None = None
    text: str | None = None
    md: str | None = None
    items: list[str] | None = None
    lang: str | None = None
    code: str | None = None
    exhibit: str | None = None
    image: str | None = None
    alt: str | None = None
    variant: Literal["warning", "info"] | None = None
    header: list[str] | None = None
    rows: list[list[str]] | None = None
    question: str | None = None
    options: list[str] | None = None
    answer: int | None = None
    checks: list[str] | None = None
    stepId: str | None = None
    title: str | None = None


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    title: str
    checks: list[str] = Field(default_factory=list)
    blocks: list[Block] = Field(default_factory=list)


class ConceptCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quizBlockIds: list[str] = Field(default_factory=list)


class LabSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    specVersion: int = 1
    lab: LabMeta
    steps: list[Step] = Field(min_length=1)
    conceptCheck: ConceptCheck | None = None


def json_schema() -> dict[str, Any]:
    """Exported for CI and the frontend (§4.2 validation)."""
    return LabSpec.model_json_schema()


def validate_spec(raw: Any) -> LabSpec:
    return LabSpec.model_validate(raw)
