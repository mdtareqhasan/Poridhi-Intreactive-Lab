"""FastAPI application entrypoint (Â§6.2)."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .db import SessionLocal, engine, init_db
from .routers import auth as auth_router
from .routers import content as content_router
from .routers import labs as labs_router
from .routers import sessions as sessions_router
from .routers import ws as ws_router
from .services import catalog, session_manager

logging.basicConfig(level=settings.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("puku")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        catalog.seed_from_content(db)
        _seed_admin(db)
        from .auth import seed_demo_accounts

        seed_demo_accounts(db)
    finally:
        db.close()
    try:
        session_manager.reconcile_on_startup()
    except Exception:
        log.warning("startup reconciliation skipped (docker unavailable?)", exc_info=True)

    reaper = asyncio.create_task(session_manager.reaper_loop())
    try:
        yield
    finally:
        reaper.cancel()


app = FastAPI(title="Puku Interactive Learning Hub API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:15174", "http://127.0.0.1:15174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(labs_router.router)
app.include_router(sessions_router.router)
app.include_router(content_router.router)
app.include_router(ws_router.router)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ready", "database": "ok"}


def _seed_admin(db) -> None:
    """Create the bootstrap admin account from ADMIN_EMAIL/ADMIN_PASSWORD once."""
    email = settings.admin_email
    if not email:
        return
    from .auth import ensure_demo_user

    ensure_demo_user(
        db, email, role="admin", password=settings.admin_password or "change-me-now"
    )

