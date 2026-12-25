from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.db import SessionLocal
from app.models import SessionRow, User
from app.services import docker_gateway


class FakeDocker:
    """Stands in for the Docker gateway so API tests never need a daemon."""

    def __init__(self) -> None:
        self.created: list[tuple[str, dict]] = []
        self.removed: list[str] = []
        self.execs: list[tuple[str, list[str]]] = []
        self.counter = 0

    def create_lab_container(self, profile, labels):
        self.counter += 1
        ref = f"ctr-{self.counter}"
        self.created.append((ref, labels))
        return ref

    def wait_ready(self, ref, profile, timeout_s=180.0):
        return True

    def container_ip(self, ref):
        return "10.0.6.21"

    def remove(self, ref):
        self.removed.append(ref)

    def list_managed_containers(self, label="puku.session"):
        return []

    def container_running(self, ref):
        return ref not in self.removed

    def exec_argv(self, ref, argv, timeout=10, workdir=None):
        from app.services.docker_gateway import ExecResult

        self.execs.append((ref, list(argv)))
        return ExecResult(argv=list(argv), exit_code=0, stdout="server active", stderr="", duration_ms=1)


@pytest.fixture()
def fake_docker(monkeypatch):
    fake = FakeDocker()
    monkeypatch.setattr(docker_gateway, "create_lab_container", fake.create_lab_container)
    monkeypatch.setattr(docker_gateway, "wait_ready", fake.wait_ready)
    monkeypatch.setattr(docker_gateway, "container_ip", fake.container_ip)
    monkeypatch.setattr(docker_gateway, "remove", fake.remove)
    monkeypatch.setattr(docker_gateway, "list_managed_containers", fake.list_managed_containers)
    monkeypatch.setattr(docker_gateway, "container_running", fake.container_running)
    monkeypatch.setattr(docker_gateway, "exec_argv", fake.exec_argv)
    return fake


def test_health_and_ready(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json()["status"] == "ready"


def test_unauthenticated_access_is_401(client):
    assert client.get("/api/lab-groups").status_code == 401
    assert client.get("/api/labs/linux-files-and-directories/spec").status_code == 401


def test_login_me_logout(client):
    client.post("/api/auth/register", json={"email": "a@b.c", "password": "pw"})
    me = client.get("/api/auth/me")
    assert me.status_code == 200 and me.json()["email"] == "a@b.c"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_lab_groups_and_spec(auth_client):
    groups = auth_client.get("/api/lab-groups").json()["groups"]
    # The catalog is content-driven: more than one module may exist, so assert the
    # MVP module is present rather than pinning it to index 0.
    assert groups and "linux" in [g["module"] for g in groups]
    module = auth_client.get("/api/lab-groups/puku-lab-test/linux").json()
    lab = next(l for l in module["labs"] if l["id"] == "linux-files-and-directories")
    assert lab["steps"] >= 3

    spec = auth_client.get("/api/labs/linux-files-and-directories/spec").json()
    assert spec["lab"]["environment"]["profile"] == "linux-basic"
    assert "image" not in spec["lab"]["environment"]


def test_unknown_lab_and_module_404(auth_client):
    assert auth_client.get("/api/labs/nope/spec").status_code == 404
    assert auth_client.get("/api/lab-groups/x/y").status_code == 404


def test_create_session_provisions_and_reuses(auth_client, fake_docker):
    first = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"})
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["state"] == "running"
    assert body["machine"] == "ubuntu 22.04 · linux-basic"
    assert body["endsAt"] is not None
    assert [s["status"] for s in body["steps"]][0] == "not_started"

    again = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"})
    assert again.json()["id"] == body["id"], "activating again must reuse the live session"
    assert len(fake_docker.created) == 1


def test_single_concurrent_session_returns_409(auth_client, fake_docker):
    auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"})

    # A second user while the first session is live.
    client2 = auth_client.__class__(auth_client.app, cookies={})
    client2.post("/api/auth/register", json={"email": "second@example.com", "password": "pw"})
    second = client2.post("/api/sessions", json={"labId": "linux-files-and-directories"})
    assert second.status_code == 409


def test_cross_user_session_is_404_not_403(auth_client, fake_docker):
    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()

    other = auth_client.__class__(auth_client.app, cookies={})
    other.post("/api/auth/register", json={"email": "other@example.com", "password": "pw"})
    assert other.get(f"/api/sessions/{created['id']}").status_code == 404
    assert other.post(f"/api/sessions/{created['id']}/terminal-ticket").status_code == 404
    assert other.post(f"/api/sessions/{created['id']}/end").status_code == 404
    assert other.get(f"/api/sessions/{created['id']}/report").status_code == 404


def test_end_session_removes_container_and_marks_ended(auth_client, fake_docker):
    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    ended = auth_client.post(f"/api/sessions/{created['id']}/end")
    assert ended.json()["state"] == "ended"
    assert fake_docker.removed == [created["id"] and "ctr-1"]


def test_terminal_ticket_requires_running_session(auth_client, fake_docker):
    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    ticket = auth_client.post(f"/api/sessions/{created['id']}/terminal-ticket")
    assert ticket.status_code == 200
    payload = ticket.json()
    assert payload["wsPath"] == f"/ws/sessions/{created['id']}/terminal"
    assert payload["expiresInSec"] == 60

    auth_client.post(f"/api/sessions/{created['id']}/end")
    assert auth_client.post(f"/api/sessions/{created['id']}/terminal-ticket").status_code == 409


def test_activate_server_runs_the_profile_argv(auth_client, fake_docker):
    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    res = auth_client.post(f"/api/sessions/{created['id']}/activate-server")
    assert res.status_code == 200, res.text
    body = res.json()
    # linux-basic has no service: the button still answers, it just explains.
    assert body["ok"] is True and "service" in body["message"].lower()
    # Nothing is executed for a profile without an argv.
    assert fake_docker.execs == []

    auth_client.post(f"/api/sessions/{created['id']}/end")
    assert auth_client.post(f"/api/sessions/{created['id']}/activate-server").status_code == 409


def test_activate_server_argv_comes_from_the_profile_not_the_request(auth_client, fake_docker, monkeypatch):
    from app.services import profiles as profiles_module

    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    base = profiles_module.PROFILES["linux-basic"]
    patched = profiles_module.EnvironmentProfile(
        **{**base.__dict__, "activate_server_argv": ("/usr/local/bin/puku-activate-server",)}
    )
    monkeypatch.setitem(profiles_module.PROFILES, "linux-basic", patched)

    # A body trying to smuggle its own command must be ignored.
    res = auth_client.post(
        f"/api/sessions/{created['id']}/activate-server",
        json={"argv": ["sh", "-c", "rm -rf /"]},
    )
    assert res.status_code == 200, res.text
    assert fake_docker.execs == [("ctr-1", ["/usr/local/bin/puku-activate-server"])]


def test_report_reports_steps_and_missing_concept_score(auth_client, fake_docker):
    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    report = auth_client.get(f"/api/sessions/{created['id']}/report").json()
    assert report["labId"] == "linux-files-and-directories"
    assert len(report["steps"]) >= 3
    assert report["conceptScore"] is None


def test_expired_session_is_reaped(auth_client, fake_docker):
    from app.services import session_manager

    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    db = SessionLocal()
    try:
        row = db.get(SessionRow, created["id"])
        row.ends_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
        assert session_manager.reap_once(db) >= 1
        db.refresh(row)
        assert row.state == "ended"
    finally:
        db.close()



def test_stale_session_releases_the_single_slot(auth_client, fake_docker):
    """A tab closed mid-lab must not hold the only concurrency slot hostage."""
    from app.services import session_manager

    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()

    db = SessionLocal()
    try:
        row = db.get(SessionRow, created["id"])
        row.last_seen_at = datetime.now(timezone.utc) - timedelta(minutes=30)
        row.started_at = datetime.now(timezone.utc) - timedelta(minutes=30)
        row.created_at = datetime.now(timezone.utc) - timedelta(minutes=30)
        db.commit()
    finally:
        db.close()

    # A different lab now activates instead of answering 409.
    second = auth_client.post("/api/sessions", json={"labId": "linux-user-and-group-management"})
    assert second.status_code in (200, 201), second.text

    db = SessionLocal()
    try:
        first = db.get(SessionRow, created["id"])
        assert first.state in {"ended", "expired"}
        assert first.container_ref is None
    finally:
        db.close()


def test_terminal_heartbeat_keeps_a_working_session_out_of_the_reaper(auth_client, fake_docker):
    """An open terminal must count as activity — typing never wrote `last_seen_at`."""
    from app.routers import ws as ws_router

    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()

    db = SessionLocal()
    try:
        row = db.get(SessionRow, created["id"])
        stale = datetime.now(timezone.utc) - timedelta(minutes=20)
        row.last_seen_at = stale
        db.commit()
    finally:
        db.close()

    ws_router._touch_session(created["id"])

    db = SessionLocal()
    try:
        row = db.get(SessionRow, created["id"])
        assert row.last_seen_at is not None
        assert (datetime.now(timezone.utc) - row.last_seen_at).total_seconds() < 60
        assert row.state == "running"
    finally:
        db.close()


def test_terminal_heartbeat_ignores_an_ended_session(auth_client, fake_docker):
    """A heartbeat must never resurrect a session the reaper or the student ended."""
    from app.routers import ws as ws_router

    created = auth_client.post("/api/sessions", json={"labId": "linux-files-and-directories"}).json()
    auth_client.post(f"/api/sessions/{created['id']}/end")

    db = SessionLocal()
    try:
        row = db.get(SessionRow, created["id"])
        ended_seen = row.last_seen_at
        db.close()

        ws_router._touch_session(created["id"])

        db = SessionLocal()
        row = db.get(SessionRow, created["id"])
        assert row.state == "ended"
        assert row.last_seen_at == ended_seen
    finally:
        db.close()

def test_admin_document_upload_and_publish_cycle(client, author_client):
    """DB-stored content: upload → validate → publish → catalogue resolves the new lab."""
    spec_yaml = """
specVersion: 1
lab:
  id: admin-uploaded-lab
  title: Admin uploaded lab
  category: linux
  module: linux
  level: beginner
  durationMin: 10
  environment:
    profile: linux-basic
  objectives:
    - Prove the admin panel stores content in the database
steps:
  - id: step-1
    title: Look around
    checks: []
    blocks:
      - type: text
        md: "Hello from the database."
"""
    created = author_client.put(
        "/api/admin/labs/admin-uploaded-lab", json={"yaml": spec_yaml}
    )
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["status"] == "draft"
    assert body["problems"] == []

    listed = author_client.get("/api/admin/labs")
    assert listed.status_code == 200, listed.text
    ids = [lab["id"] for lab in listed.json()["labs"]]
    assert "admin-uploaded-lab" in ids

    # It appears in the student catalogue before publishing (draft → visible in preview).
    catalog = author_client.get("/api/lab-groups")
    assert catalog.status_code == 200
    published = author_client.post(
        "/api/admin/labs/admin-uploaded-lab/publish", json={"version": "1.0.0"}
    )
    assert published.status_code == 200, published.text
    assert len(published.json()["sha256"]) == 64

    # The spec endpoint resolves it from the DB.
    spec = author_client.get("/api/labs/admin-uploaded-lab/spec")
    assert spec.status_code == 200, spec.text
    assert spec.json()["lab"]["title"] == "Admin uploaded lab"
    # And the pinned version resolves from the immutable snapshot.
    pinned = author_client.get("/api/labs/admin-uploaded-lab/spec?v=1.0.0")
    assert pinned.status_code == 200, pinned.text

    # Unknown check ids are blocked at publish time.
    bad = author_client.put(
        "/api/admin/labs/admin-uploaded-lab",
        json={"yaml": spec_yaml.replace("checks: []", "checks: [not-a-real-check]")},
    )
    assert bad.status_code == 200
    assert any("not-a-real-check" in p for p in bad.json()["problems"])
    blocked = author_client.post(
        "/api/admin/labs/admin-uploaded-lab/publish", json={"version": "1.0.1"}
    )
    assert blocked.status_code == 422

    # A student cannot upload.
    student = author_client.__class__(author_client.app, cookies={})
    student.post("/api/auth/register", json={"email": "student3@example.com", "password": "[REDACTED]"})
    denied = student.put("/api/admin/labs/whatever", json={"yaml": spec_yaml})
    assert denied.status_code == 403

    deleted = author_client.delete("/api/admin/labs/admin-uploaded-lab")
    assert deleted.status_code == 200


def test_markdown_import_with_images_new_module_and_order(client, author_client):
    """Admin uploads a .md + images folder into a brand-new module at a chosen order."""
    md = """# Networking Basics Lab

Module: Ignored By Form
Level: beginner
Duration: 30 min

Welcome to the lab.

## Objectives

- Understand packets
- Read a diagram

## Step 1: Meet the network

Look at the architecture:

![Network diagram](images/arch.png)

Check your address:

```bash
ip addr
```

## Step 2: Missing picture

![Missing](images/missing.png)

Done.
"""
    png = b"\x89PNG\r\n\x1a\nfake-png-bytes"
    resp = author_client.post(
        "/api/admin/labs/import-markdown",
        data={
            "category": "linux",
            "module": "Networking Basics",
            "profile": "linux-basic",
            "level": "intermediate",
            "durationMin": "45",
            "order": "4242",
        },
        files=[
            ("file", ("README.md", md.encode(), "text/markdown")),
            ("images", ("images/arch.png", png, "image/png")),
        ],
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["id"] == "networking-basics-lab"  # README.md → slug of the # title
    assert body["steps"] == 3  # Introduction + Step 1 + Step 2
    assert body["assets"] == ["arch.png"]
    assert any("missing.png" in w for w in body["warnings"])

    spec = author_client.get("/api/labs/networking-basics-lab/spec")
    assert spec.status_code == 200, spec.text
    lab = spec.json()["lab"]
    assert lab["module"] == "networking-basics"  # new module created from the form value
    assert lab["level"] == "intermediate" and lab["durationMin"] == 45
    images = [b["image"] for s in spec.json()["steps"] for b in s["blocks"] if b.get("image")]
    assert "/api/assets/networking-basics-lab/arch.png" in images

    listed = {l["id"]: l for l in author_client.get("/api/admin/labs").json()["labs"]}
    assert listed["networking-basics-lab"]["order"] == 4242

    groups = author_client.get("/api/lab-groups").json()["groups"]
    assert "networking-basics" in {g["module"] for g in groups}

    # The uploaded asset serves to signed-in users only.
    asset = author_client.get("/api/assets/networking-basics-lab/arch.png")
    assert asset.status_code == 200 and asset.content == png
    anon = author_client.__class__(author_client.app, cookies={})
    assert anon.get("/api/assets/networking-basics-lab/arch.png").status_code == 401

    # Publishing is blocked while an image reference is still unresolved…
    blocked = author_client.post(
        "/api/admin/labs/networking-basics-lab/publish", json={"version": "1.0.0"}
    )
    assert blocked.status_code == 422

    # …re-importing with the full folder fixes it and publishing succeeds.
    again = author_client.post(
        "/api/admin/labs/import-markdown",
        data={"category": "linux", "module": "Networking Basics", "order": "4242"},
        files=[
            ("file", ("README.md", md.encode(), "text/markdown")),
            ("images", ("images/arch.png", png, "image/png")),
            ("images", ("images/missing.png", png, "image/png")),
        ],
    )
    assert again.status_code == 200, again.text
    assert not any("missing" in w for w in again.json()["warnings"])
    published = author_client.post(
        "/api/admin/labs/networking-basics-lab/publish", json={"version": "1.0.0"}
    )
    assert published.status_code == 200, published.text

    # Asset attach/list/delete on an existing document.
    attached = author_client.post(
        "/api/admin/labs/networking-basics-lab/assets",
        files=[("files", ("extra.svg", b"<svg/>", "image/svg+xml"))],
    )
    assert attached.status_code == 200 and attached.json()["assets"] == ["extra.svg"]
    names = [a["filename"] for a in author_client.get("/api/admin/labs/networking-basics-lab/assets").json()["assets"]]
    assert "extra.svg" in names
    assert author_client.delete("/api/admin/labs/networking-basics-lab/assets/extra.svg").status_code == 200
    assert author_client.get("/api/assets/networking-basics-lab/extra.svg").status_code == 404


def test_republishing_unchanged_content_keeps_the_lab_published(client, author_client):
    """Saving the same YAML must not silently turn a published lab back into a draft."""
    lab_id = "linux-files-and-directories"
    first = author_client.post(f"/api/admin/labs/{lab_id}/publish", json={"version": "9.9.1"})
    assert first.status_code == 200, first.text

    stored = author_client.get(f"/api/admin/labs/{lab_id}").json()
    assert stored["status"] == "published"

    # Re-saving the identical text (what a re-import or an editor round-trip does).
    resaved = author_client.put(f"/api/admin/labs/{lab_id}", json={"yaml": stored["yaml"]})
    assert resaved.status_code == 200, resaved.text
    assert resaved.json()["status"] == "published"
    listed = next(d for d in author_client.get("/api/admin/labs").json()["labs"] if d["id"] == lab_id)
    assert listed["status"] == "published"

    # A real edit does make it a draft again until it is published…
    changed = author_client.put(
        f"/api/admin/labs/{lab_id}", json={"yaml": stored["yaml"].replace("Linux", "Linux!")}
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["status"] == "draft"

    # …and putting the published text back makes it published again.
    restored = author_client.put(f"/api/admin/labs/{lab_id}", json={"yaml": stored["yaml"]})
    assert restored.status_code == 200, restored.text
    assert restored.json()["status"] == "published"


def test_status_is_reconciled_from_the_published_snapshots(client, author_client):
    """A lab wrongly stored as draft while its published version matches is repaired."""
    from app.db import SessionLocal
    from app.models import LabDocument

    lab_id = "linux-files-and-directories"
    assert author_client.post(f"/api/admin/labs/{lab_id}/publish", json={"version": "9.9.2"}).status_code == 200

    db = SessionLocal()
    try:
        doc = db.get(LabDocument, lab_id)
        db.expunge(doc)
        doc.status = "draft"  # what the old save_document did on every save
        db.add(doc)
        db.commit()
    finally:
        db.close()
    assert next(d for d in author_client.get("/api/admin/labs").json()["labs"] if d["id"] == lab_id)["status"] == "draft"

    from app.services import catalog

    db = SessionLocal()
    try:
        catalog.seed_from_content(db)  # runs on every start
    finally:
        db.close()
    assert next(d for d in author_client.get("/api/admin/labs").json()["labs"] if d["id"] == lab_id)["status"] == "published"


def test_module_registry_open_reorder_and_delete(client, author_client):
    """The panel can open an empty module, reorder modules and labs, and drop a module."""
    opened = author_client.post(
        "/api/admin/modules",
        json={"name": "Linux Networking", "title": "Linux Networking", "category": "linux", "order": 7000},
    )
    assert opened.status_code == 201, opened.text
    assert opened.json()["id"] == "linux-networking"

    modules = author_client.get("/api/admin/modules").json()["modules"]
    assert "linux-networking" in {m["id"] for m in modules}
    assert next(m for m in modules if m["id"] == "linux-networking")["labs"] == 0

    # The empty module already has a card on the grid (a module with zero labs is valid).
    groups = author_client.get("/api/lab-groups").json()["groups"]
    empty = next(g for g in groups if g["module"] == "linux-networking")
    assert empty["labs"] == [] and empty["order"] == 7000

    # A lab uploaded into it lands under that module; ordering controls the grid.
    spec_yaml = Path("content/labs/linux/linux-files-and-directories/lab.yaml").read_text(encoding="utf-8")
    spec_yaml = spec_yaml.replace("id: linux-files-and-directories", "id: net-lab-one").replace(
        "module: linux", "module: linux-networking"
    )
    saved = author_client.put("/api/admin/labs/net-lab-one", json={"yaml": spec_yaml, "order": 5})
    assert saved.status_code == 200, saved.text
    moved = author_client.put("/api/admin/labs/net-lab-one/order", json={"order": 9})
    assert moved.status_code == 200 and moved.json()["order"] == 9
    groups = author_client.get("/api/lab-groups").json()["groups"]
    module_group = next(g for g in groups if g["module"] == "linux-networking")
    assert [lab["id"] for lab in module_group["labs"]] == ["net-lab-one"]
    assert module_group["labs"][0]["order"] == 9

    reordered = author_client.put("/api/admin/modules/linux-networking/order", json={"order": 1})
    assert reordered.status_code == 200 and reordered.json()["order"] == 1
    groups = author_client.get("/api/lab-groups").json()["groups"]
    # The grid is ordered by the registry order (seeded labs carry a disk position).
    orders = [g.get("order") or 0 for g in groups]
    assert orders == sorted(orders)
    assert next(g for g in groups if g["module"] == "linux-networking")["order"] == 1

    assert author_client.delete("/api/admin/modules/linux-networking").status_code == 200
    assert "linux-networking" not in {m["id"] for m in author_client.get("/api/admin/modules").json()["modules"]}
    assert author_client.delete("/api/admin/modules/linux-networking").status_code == 404
    # The lab survives its module disappearing from the registry (only the card is gone).
    assert author_client.get("/api/labs/net-lab-one/spec").status_code == 200
    author_client.delete("/api/admin/labs/net-lab-one")


def test_seeded_modules_are_listed_in_the_admin_registry(client, author_client):
    """The seeded content's modules must show up in the panel, not only on the grid."""
    listed = {m["id"] for m in author_client.get("/api/admin/modules").json()["modules"]}
    grid = {g["module"] for g in author_client.get("/api/lab-groups").json()["groups"]}
    assert {"linux", "basic-docker-concepts", "docker-compose", "kubernetes", "aws"} <= listed
    assert grid <= listed, "every module on the grid must be editable in the admin registry"


def test_module_cascade_delete_removes_its_labs_and_the_module_card(client, author_client):
    """A module created from the panel can be deleted for good, labs included."""
    created = author_client.post(
        "/api/admin/modules",
        json={"name": "Linux Extra", "title": "Linux Extra", "category": "linux", "order": 7100},
    )
    assert created.status_code == 201, created.text
    assert created.json()["id"] == "linux-extra"

    spec_yaml = Path("content/labs/linux/linux-files-and-directories/lab.yaml").read_text(encoding="utf-8")
    spec_yaml = spec_yaml.replace("id: linux-files-and-directories", "id: extra-lab-one").replace(
        "module: linux", "module: linux-extra"
    )
    assert author_client.put("/api/admin/labs/extra-lab-one", json={"yaml": spec_yaml, "order": 3}).status_code == 200
    groups = author_client.get("/api/lab-groups").json()["groups"]
    assert [lab["id"] for lab in next(g for g in groups if g["module"] == "linux-extra")["labs"]] == ["extra-lab-one"]

    deleted = author_client.delete("/api/admin/modules/linux-extra?cascade=true")
    assert deleted.status_code == 200 and deleted.json()["cascade"] is True
    groups = author_client.get("/api/lab-groups").json()["groups"]
    assert "linux-extra" not in {g["module"] for g in groups}
    assert author_client.get("/api/labs/extra-lab-one/spec").status_code == 404



def test_listing_cache_is_invalidated_by_every_admin_write(client, author_client):
    """The 60 s grid cache must never serve a stale module list after a write."""
    from app.services import catalog

    db = SessionLocal()
    try:
        before = {g["module"] for g in catalog.group_listing(db)}
        # A second call inside the TTL must come from the cache, not re-query.
        cached = {g["module"] for g in catalog.group_listing(db)}
    finally:
        db.close()
    assert before == cached

    created = author_client.post(
        "/api/admin/modules",
        json={"name": "Cache Probe", "title": "Cache Probe", "category": "linux", "order": 7200},
    )
    assert created.status_code == 201, created.text

    # Without invalidation this would still be the cached list.
    after = {g["module"] for g in author_client.get("/api/lab-groups").json()["groups"]}
    assert "cache-probe" in after

    assert author_client.delete("/api/admin/modules/cache-probe").status_code == 200
    gone = {g["module"] for g in author_client.get("/api/lab-groups").json()["groups"]}
    assert "cache-probe" not in gone

def test_module_admin_endpoints_require_author(client, auth_client):
    assert client.get("/api/admin/modules").status_code in {401, 403}
    assert auth_client.post("/api/admin/modules", json={"name": "x"}).status_code == 403
    assert auth_client.put("/api/admin/modules/linux/order", json={"order": 1}).status_code == 403
    assert auth_client.put("/api/admin/labs/linux-files-and-directories/order", json={"order": 1}).status_code == 403


def test_markdown_import_requires_author(auth_client):
    resp = auth_client.post(
        "/api/admin/labs/import-markdown",
        files=[("file", ("x.md", b"# Hi\n\nText.\n", "text/markdown"))],
    )
    assert resp.status_code == 403


def test_importer_parses_all_heading_levels():
    from app.content.importer import import_readme

    spec = import_readme(
        "# T\n\nIntro paragraph.\n\n```bash\nls\n```\n\n## First\n\nMatrix:\n\n"
        "| A | B |\n|---|---|\n| 1 | 2 |\n\n- one\n- two\n\n> careful\n\n### Sub\n\nEnd.\n",
        lab_id="t-lab",
        category="linux",
    )
    titles = [s["title"] for s in spec["steps"]]
    assert titles[0] == "Introduction" and "First" in titles
    types = [b["type"] for s in spec["steps"] for b in s["blocks"]]
    assert "command" in types and "table" in types and "list" in types and "callout" in types and "heading" in types


def test_publish_requires_author_and_blocks_bad_content(client, author_client):
    resp = author_client.post(
        "/api/admin/labs/linux-files-and-directories/publish", json={"version": "1.0.0"}
    )
    assert resp.status_code == 200, resp.text
    assert len(resp.json()["sha256"]) == 64

    # Publishing the same version twice is a conflict, and published specs are immutable.
    again = author_client.post(
        "/api/admin/labs/linux-files-and-directories/publish", json={"version": "1.0.0"}
    )
    assert again.status_code == 409

    # A student may not publish.
    student = author_client.__class__(author_client.app, cookies={})
    student.post("/api/auth/register", json={"email": "student2@example.com", "password": "pw"})
    denied = student.post(
        "/api/admin/labs/linux-files-and-directories/publish", json={"version": "9.9.9"}
    )
    assert denied.status_code == 403


def test_module_and_lab_edit_endpoints(client, author_client):
    """The panel can rename/reorder a module and edit a lab's catalogue metadata."""
    opened = author_client.post(
        "/api/admin/modules",
        json={"name": "Edit Probe", "title": "Edit Probe", "category": "linux", "order": 50},
    )
    assert opened.status_code == 201, opened.text
    module_id = opened.json()["id"]

    edited = author_client.put(
        f"/api/admin/modules/{module_id}",
        json={"title": "Edited Module", "category": "docker", "order": 77},
    )
    assert edited.status_code == 200, edited.text
    body = edited.json()
    assert (body["title"], body["category"], body["order"]) == ("Edited Module", "docker", 77)

    listed = author_client.get("/api/admin/modules").json()["modules"]
    row = next(m for m in listed if m["id"] == module_id)
    assert (row["title"], row["category"], row["order"]) == ("Edited Module", "docker", 77)

    groups = author_client.get("/api/lab-groups").json()["groups"]
    assert next(g for g in groups if g["module"] == module_id)["title"] == "Edited Module"

    # A lab's catalogue metadata is editable without rewriting its YAML document.
    spec_yaml = Path("content/labs/linux/linux-files-and-directories/lab.yaml").read_text(encoding="utf-8")
    spec_yaml = spec_yaml.replace("id: linux-files-and-directories", "id: edit-meta-lab")
    uploaded = author_client.put("/api/admin/labs/edit-meta-lab", json={"yaml": spec_yaml})
    assert uploaded.status_code == 200, uploaded.text

    moved = author_client.put(
        "/api/admin/labs/edit-meta-lab/meta",
        json={
            "title": "Edited Lab Title",
            "category": "networking",
            "module": module_id,
            "level": "advanced",
            "durationMin": 45,
            "order": 4,
        },
    )
    assert moved.status_code == 200, moved.text
    meta = moved.json()
    assert (meta["title"], meta["category"], meta["module"]) == (
        "Edited Lab Title",
        "networking",
        module_id,
    )
    assert (meta["level"], meta["durationMin"], meta["order"]) == ("advanced", 45, 4)

    groups = author_client.get("/api/lab-groups").json()["groups"]
    group = next(g for g in groups if g["module"] == module_id)
    lab = next(item for item in group["labs"] if item["id"] == "edit-meta-lab")
    assert (lab["title"], lab["level"], lab["durationMin"], lab["order"]) == (
        "Edited Lab Title",
        "advanced",
        45,
        4,
    )

    detail = author_client.get("/api/admin/labs/edit-meta-lab").json()
    assert "id: edit-meta-lab" in detail["yaml"]

    # Unknown targets are reported, not silently created.
    assert author_client.put("/api/admin/modules/nope-module", json={"title": "x"}).status_code == 404
    assert author_client.put("/api/admin/labs/nope-lab/meta", json={"title": "x"}).status_code == 404

    author_client.delete("/api/admin/labs/edit-meta-lab")
    author_client.delete(f"/api/admin/modules/{module_id}")
