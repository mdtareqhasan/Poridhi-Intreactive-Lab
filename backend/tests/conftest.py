from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

TMP = Path(tempfile.mkdtemp(prefix="puku-test-"))

os.environ["DATABASE_URL"] = f"sqlite:///{TMP / 'test.db'}"
os.environ["SPEC_STORE"] = str(TMP / "spec-store")
os.environ["AI_PROVIDER"] = "local"
os.environ["SESSION_SECRET"] = "test-secret"
# Tests exercise the real auth contract (401 without a cookie). The dev-only
# DEMO_AUTO_LOGIN switch stays off here even when it is exported in the shell.
os.environ["DEMO_AUTO_LOGIN"] = "0"


@pytest.fixture()
def client(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_client(client):
    """A logged-in student client (demo auth)."""
    resp = client.post("/api/auth/register", json={"email": "student@example.com", "password": "pw"})
    assert resp.status_code in (200, 409), resp.text
    if resp.status_code == 409:
        resp = client.post("/api/auth/login", json={"email": "student@example.com", "password": "pw"})
    assert resp.status_code == 200, resp.text
    return client


@pytest.fixture()
def author_client(client):
    from app.auth import ensure_demo_user
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        ensure_demo_user(db, "author@example.com", role="author", password="pw")
    finally:
        db.close()
    resp = client.post("/api/auth/login", json={"email": "author@example.com", "password": "pw"})
    assert resp.status_code == 200, resp.text
    return client
