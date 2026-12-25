"""AuthProvider interface + MVP local demo auth (§6.3).

Sessions are signed, httpOnly cookies. Real Poridhi SSO plugs in behind `AuthProvider`
later — nothing else in the codebase knows how identity is established.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
    return f"pbkdf2${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def _sign(value: str) -> str:
    mac = hmac.new(settings.session_secret.encode(), value.encode(), hashlib.sha256).hexdigest()
    return f"{value}.{mac}"


def _unsign(token: str) -> str | None:
    try:
        value, mac = token.rsplit(".", 1)
    except ValueError:
        return None
    expected = hmac.new(settings.session_secret.encode(), value.encode(), hashlib.sha256).hexdigest()
    return value if hmac.compare_digest(mac, expected) else None


def make_session_cookie(user_id: str, ttl_seconds: int = 60 * 60 * 24 * 7) -> str:
    payload = f"{user_id}:{int(time.time()) + ttl_seconds}"
    return _sign(urlsafe_b64encode(payload.encode()).decode())


def read_session_cookie(token: str) -> str | None:
    value = _unsign(token)
    if not value:
        return None
    try:
        decoded = urlsafe_b64decode(value.encode()).decode()
        user_id, expires = decoded.split(":")
        if int(expires) < int(time.time()):
            return None
        return user_id
    except Exception:
        return None


def set_session_cookie(response: Response, user_id: str) -> None:
    response.set_cookie(
        settings.cookie_name,
        make_session_cookie(user_id),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=60 * 60 * 24 * 7,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(settings.cookie_name, path="/")


def ensure_demo_user(db: Session, email: str, role: str = "student", password: str = "demo") -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        if user.role != role:
            user.role = role
            db.commit()
        return user
    user = User(email=email, password_hash=hash_password(password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# Demo accounts prefilled on the sign-in card (frontend ROLE_COPY must match).
DEMO_ACCOUNTS = (
    ("lab123@gmail.com", "student", "lab123"),
    ("admin123@gmail.com", "admin", "admin123"),
)


def seed_demo_accounts(db: Session) -> list[str]:
    """Create the demo student/admin accounts once (idempotent).

    Runs outside production by default, or anywhere when DEMO_SEED_ACCOUNTS=1
    (the demo deployment). Existing accounts (even with a changed password)
    are left untouched apart from the role sync in ensure_demo_user.
    Returns the emails that were newly created.
    """
    if not (settings.demo_seed_accounts or settings.app_env != "production"):
        return []
    created: list[str] = []
    for email, role, password in DEMO_ACCOUNTS:
        existed = db.scalar(select(User).where(User.email == email)) is not None
        ensure_demo_user(db, email, role=role, password=password)
        if not existed:
            created.append(email)
    return created


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(settings.cookie_name)
    if not token:
        # DEMO_AUTO_LOGIN (dev only): with no login screen yet, fall back to the demo
        # account so the running app can be exercised from the browser.
        if settings.demo_auto_login and settings.app_env != "production":
            return ensure_demo_user(db, "demo@example.com")
        raise HTTPException(status_code=401, detail="not authenticated")
    user_id = read_session_cookie(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="invalid session")
    user = db.get(User, user_id)
    if not user:
        if settings.demo_auto_login and settings.app_env != "production":
            return ensure_demo_user(db, "demo@example.com")
        raise HTTPException(status_code=401, detail="not authenticated")
    return user


def require_author(user: User = Depends(current_user)) -> User:
    if user.role not in {"author", "admin"}:
        raise HTTPException(status_code=403, detail="author role required")
    return user


def optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    try:
        return current_user(request, db)
    except HTTPException:
        return None
