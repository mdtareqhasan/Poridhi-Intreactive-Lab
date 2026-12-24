"""Demo auth endpoints (§6.3). Real SSO plugs in behind the same shapes later."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import (
    clear_session_cookie,
    current_user,
    ensure_demo_user,
    hash_password,
    set_session_cookie,
    verify_password,
)
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)) -> dict:
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid credentials")
    set_session_cookie(response, user.id)
    return {"id": user.id, "email": user.email, "role": user.role}


@router.post("/register")
def register(body: LoginIn, response: Response, db: Session = Depends(get_db)) -> dict:
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="email already registered")
    user = User(email=body.email, password_hash=hash_password(body.password), role="student")
    db.add(user)
    db.commit()
    set_session_cookie(response, user.id)
    return {"id": user.id, "email": user.email, "role": user.role}


@router.post("/logout")
def logout(response: Response) -> dict:
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    return {"id": user.id, "email": user.email, "role": user.role}
