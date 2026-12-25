"""GitHub repo importer: discovery, asset download and the admin endpoint."""

from __future__ import annotations

import pytest

from app.content import github_import

PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452")


class FakeGitHub:
    """Stands in for the REST client: a tree plus blob contents."""

    def __init__(self, files: dict[str, bytes], default_branch: str = "main") -> None:
        self.files = files
        self.default_branch = default_branch
        self.downloads: list[str] = []

    def close(self) -> None:  # pragma: no cover - exercised by the context manager
        pass

    def repo_meta(self, owner: str, repo: str):
        return {"default_branch": self.default_branch}

    def branches(self, owner: str, repo: str):
        return [self.default_branch, "dev"]

    def resolve_ref(self, owner: str, repo: str, ref):
        if ref and ref not in self.branches(owner, repo):
            raise github_import.GitHubImportError(f"Branch or tag {ref!r} not found in {owner}/{repo}.")
        return ref or self.default_branch

    def tree(self, owner: str, repo: str, ref: str):
        return [
            {"path": path, "type": "blob", "sha": f"sha-{index}"}
            for index, path in enumerate(sorted(self.files))
        ]

    def blob(self, owner: str, repo: str, sha: str) -> bytes:
        index = int(sha.removeprefix("sha-"))
        path = sorted(self.files)[index]
        self.downloads.append(path)
        return self.files[path]


MARKDOWN = """# Networking Basics

Module: networking
Level: beginner

Intro paragraph about packets.

## Inspect the address

Run this:

```bash
ip addr show
```

![Address diagram](diagrams/addr.png)

## Next step

More reading with an external image:

![External](https://example.com/x.png)
"""

YAML_LAB = """specVersion: 1
lab:
  id: repo-yaml-lab
  title: Repo YAML Lab
  category: linux
  module: linux
  level: beginner
  durationMin: 30
  environment:
    profile: linux-basic
  objectives:
    - Read a YAML lab from a repo
steps:
  - id: step-1-look
    title: Look at the diagram
    checks: []
    blocks:
      - type: diagram
        image: assets/flow.svg
        alt: flow
"""

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"></svg>'


def repo_files() -> dict[str, bytes]:
    return {
        "labs/networking/README.md": MARKDOWN.encode(),
        "labs/networking/diagrams/addr.png": PNG,
        "labs/yaml-lab/lab.yaml": YAML_LAB.encode(),
        "labs/yaml-lab/assets/flow.svg": SVG,
        "docs/notes.txt": b"not a lab",
    }


def test_parse_repo_url_variants():
    ref = github_import.parse_repo_url("https://github.com/acme/labs")
    assert (ref.owner, ref.repo, ref.ref, ref.folder) == ("acme", "labs", None, None)

    ref = github_import.parse_repo_url("https://github.com/acme/labs/tree/dev/labs/linux")
    assert (ref.ref, ref.folder) == ("dev", "labs/linux")

    ref = github_import.parse_repo_url("acme/labs")
    assert (ref.owner, ref.repo) == ("acme", "labs")

    ref = github_import.parse_repo_url("https://github.com/acme/labs.git")
    assert ref.repo == "labs"

    with pytest.raises(github_import.GitHubImportError):
        github_import.parse_repo_url("not a repo url at all")


def test_discover_labs_prefers_yaml_and_readme():
    files = repo_files()
    entries = [{"path": p, "type": "blob", "sha": "s"} for p in files]
    candidates, skipped = github_import.discover_labs(entries)
    kinds = {c.slug: c.kind for c in candidates}
    assert kinds == {"networking": "markdown", "yaml-lab": "yaml"}
    assert skipped == []
    yaml_lab = next(c for c in candidates if c.slug == "yaml-lab")
    assert yaml_lab.image_paths == ["labs/yaml-lab/assets/flow.svg"]


def test_import_markdown_lab_stores_images_and_rewrites_references(client):
    from app.db import SessionLocal
    from app.services import documents

    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db,
            url="acme/labs",
            category="networking",
            module="networking",
            user_id="author-1",
            client=FakeGitHub(repo_files()),
        )
        assert result["repo"] == "acme/labs"
        assert result["ref"] == "main"
        assert result["count"] == 2

        md = next(item for item in result["imported"] if item["id"] == "networking")
        assert md["ok"] is True, md
        assert md["images"] == ["addr.png"]
        assert md["status"] in {"draft", "published"}

        doc = documents.get_document(db, "networking")
        assert "/api/assets/networking/addr.png" in doc.yaml_text
        assert "https://example.com/x.png" in doc.yaml_text
        spec = documents.parse_spec(doc.yaml_text)
        assert spec.lab.category == "networking"
        assert [s.title for s in spec.steps] == ["Introduction", "Inspect the address", "Next step"]

        asset = documents.get_asset(db, "networking", "addr.png")
        assert asset is not None and asset.data == PNG
    finally:
        db.close()


def test_import_yaml_lab_keeps_the_spec_and_its_images(client):
    from app.db import SessionLocal
    from app.services import documents

    db = SessionLocal()
    try:
        github_import.import_from_github(
            db, url="acme/labs", user_id="author-1", client=FakeGitHub(repo_files())
        )
        doc = documents.get_document(db, "repo-yaml-lab")
        assert "/api/assets/repo-yaml-lab/flow.svg" in doc.yaml_text
        spec = documents.parse_spec(doc.yaml_text)
        assert spec.lab.id == "repo-yaml-lab"
        assert documents.get_asset(db, "repo-yaml-lab", "flow.svg") is not None
    finally:
        db.close()


def test_human_category_and_module_labels_become_schema_slugs(client):
    """A repo (or the panel) may say "Agent Security"; the schema only takes slugs."""
    from app.db import SessionLocal
    from app.services import documents

    yaml_lab = YAML_LAB.replace("category: linux", "category: Agent Security").replace(
        "module: linux", "module: Agent Security Basics"
    )
    files = {
        "labs/networking/README.md": MARKDOWN.encode(),
        "labs/networking/diagrams/addr.png": PNG,
        "labs/yaml-lab/lab.yaml": yaml_lab.encode(),
        "labs/yaml-lab/assets/flow.svg": b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
    }
    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db,
            url="acme/labs",
            category="Agent Security",
            module="Agent Security Basics",
            user_id="author-1",
            client=FakeGitHub(files),
        )
        assert result["count"] == 2
        for item in result["imported"]:
            assert item["ok"] is True, item["problems"]

        assert documents.parse_spec(documents.get_document(db, "networking").yaml_text).lab.category == "agent-security"
        yaml_spec = documents.parse_spec(documents.get_document(db, "repo-yaml-lab").yaml_text)
        assert yaml_spec.lab.category == "agent-security"
        assert yaml_spec.lab.module == "agent-security-basics"
    finally:
        db.close()


def test_missing_image_is_reported_and_flagged_in_validation(client):
    from app.db import SessionLocal

    files = {"labs/broken/README.md": b"# Broken\n\n## Step\n\n![gone](images/missing.png)\n"}
    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db, url="acme/labs", user_id="author-1", client=FakeGitHub(files)
        )
        item = result["imported"][0]
        # The import still produces a draft document; the dangling image is surfaced
        # twice: as an import warning and as a validation problem the author must fix.
        assert item["status"] == "draft"
        assert item["ok"] is False
        assert any("missing.png" in w for w in item["warnings"])
        assert any("missing.png" in p for p in item["problems"])
        assert item["images"] == []
    finally:
        db.close()


def test_dry_run_writes_nothing(client):
    from app.db import SessionLocal
    from app.services import documents

    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db, url="acme/labs", user_id="author-1", dry_run=True, client=FakeGitHub(repo_files())
        )
        assert result["dryRun"] is True
        assert result["count"] == 2
        assert documents.get_document(db, "networking") is not None  # from an earlier test
        assert documents.get_document(db, "repo-yaml-lab") is not None
    finally:
        db.close()


def test_folder_scope_limits_what_is_imported(client):
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db,
            url="acme/labs",
            folder="labs/yaml-lab",
            user_id="author-1",
            client=FakeGitHub(repo_files()),
        )
        assert [item["id"] for item in result["imported"]] == ["repo-yaml-lab"]
    finally:
        db.close()


def test_yaml_lab_with_a_registered_check_is_accepted(client):
    """A repo lab that declares real check ids imports cleanly; unknown ids are flagged."""
    from app.db import SessionLocal

    yaml_with_checks = YAML_LAB.replace("repo-yaml-lab", "repo-checked-lab").replace(
        "checks: []", "checks: [hello-file-exists]"
    )
    yaml_with_bad = YAML_LAB.replace("repo-yaml-lab", "repo-bad-check-lab").replace(
        "checks: []", "checks: [nope-not-a-check]"
    )
    files = {
        "labs/checked/lab.yaml": yaml_with_checks.encode(),
        "labs/checked/assets/flow.svg": SVG,
        "labs/bad/lab.yaml": yaml_with_bad.encode(),
        "labs/bad/assets/flow.svg": SVG,
    }
    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db, url="acme/labs", user_id="author-1", client=FakeGitHub(files)
        )
        by_id = {item["id"]: item for item in result["imported"]}
        assert by_id["repo-checked-lab"]["ok"] is True
        assert by_id["repo-checked-lab"]["problems"] == []
        bad = by_id["repo-bad-check-lab"]
        assert bad["ok"] is False
        assert any("nope-not-a-check" in p for p in bad["problems"])
    finally:
        db.close()


def test_import_endpoint_requires_author(auth_client):
    resp = auth_client.post("/api/admin/github/import", json={"url": "acme/labs"})
    assert resp.status_code == 403


def test_import_endpoint_reports_bad_url(client, author_client):
    resp = author_client.post("/api/admin/github/import", json={"url": "not a repo url"})
    assert resp.status_code == 422
    assert "GitHub" in resp.json()["detail"]


def test_import_without_a_token_uses_the_archive_not_the_rate_limited_api(client, monkeypatch):
    """Anonymous imports must not burn REST quota: the tarball transport is used."""
    from app.db import SessionLocal

    used: dict[str, object] = {}

    def fake_tarball(owner, repo, ref, token=None, timeout=120.0):
        used.setdefault("archives", []).append((owner, repo, ref))
        client = FakeGitHub(repo_files())
        client.is_archive = True
        return client

    def boom(*_args, **_kwargs):
        raise AssertionError("GitHubClient must not be used when there is no token")

    monkeypatch.setattr("app.content.github_import.TarballClient", fake_tarball)
    monkeypatch.setattr("app.content.github_import.GitHubClient", boom)
    monkeypatch.setattr("app.content.github_import._default_branch", lambda *a, **k: "trunk")

    db = SessionLocal()
    try:
        result = github_import.import_from_github(
            db, url="acme/labs", user_id="author-1", dry_run=True, limit=1
        )
        assert result["count"] == 1
        # No branch in the URL: the default branch is resolved and the archive is
        # re-opened against it (the first client only guessed "main").
        assert used["archives"][-1] == ("acme", "labs", "trunk")
    finally:
        db.close()


def test_import_endpoint_dry_run_over_http(client, author_client, monkeypatch):
    # Without a token the endpoint reads the repo through the source archive; stub that
    # transport so the test never touches the network.
    monkeypatch.setattr(
        "app.content.github_import.TarballClient",
        lambda owner, repo, ref, token=None, timeout=120.0: FakeGitHub(repo_files()),
    )
    monkeypatch.setattr("app.content.github_import._default_branch", lambda *a, **k: "main")
    monkeypatch.setattr(
        "app.content.github_import.GitHubClient", lambda token=None: FakeGitHub(repo_files())
    )
    resp = author_client.post(
        "/api/admin/github/import",
        json={"url": "https://github.com/acme/labs/tree/main/labs", "category": "docker", "dryRun": True},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["count"] == 2
    assert body["dryRun"] is True
    # A lab.yaml keeps its declared `lab.id`; a Markdown lab uses its folder slug.
    assert {item["id"] for item in body["imported"]} == {"networking", "repo-yaml-lab"}
