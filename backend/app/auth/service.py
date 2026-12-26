import hashlib
import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import identity
from app.core.config import COOKIE_SECURE, SESSION_HOURS
from app.db.core import session
from app.db.models_core import AuditLog, LoginSession, User

hasher = PasswordHasher()
_DUMMY = hasher.hash("not-a-real-password")
_failures: dict[str, list[float]] = defaultdict(list)
COOKIE = "sang_session"
router = APIRouter(prefix="/api/auth")


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def authenticate(request: Request, db: Session = Depends(session)) -> None:
    """Attach the identity; unsafe methods must also carry the CSRF token."""
    token = request.cookies.get(COOKIE)
    row = db.get(LoginSession, _digest(token)) if token else None
    user = db.get(User, row.user_id) if row and row.expires_at > datetime.now() else None
    if not user or not user.is_active:
        raise HTTPException(401, "Please log in")
    sent = request.headers.get("x-csrf-token", "").encode()
    if request.method not in ("GET", "HEAD", "OPTIONS") and not secrets.compare_digest(sent, row.csrf_token.encode()):
        raise HTTPException(403, "Security token missing or wrong; reload the page")
    request.state.identity = {"user_id": user.id, "store_id": user.store_id, "role": user.role,
                              "name": user.name, "csrf_token": row.csrf_token}


class Login(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: Login, response: Response, db: Session = Depends(session)):
    email = body.email.strip().lower()
    recent = [t for t in _failures[email] if t > time.time() - 300]
    _failures[email] = recent
    if len(recent) >= 5:
        raise HTTPException(429, "Too many attempts. Wait five minutes.")
    user = db.scalar(select(User).where(User.email == email, User.is_active))
    try:
        hasher.verify(user.password_hash if user else _DUMMY, body.password)
    except VerifyMismatchError:
        user = None
    if not user:
        recent.append(time.time())
        raise HTTPException(401, "Wrong email or password")
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    db.execute(delete(LoginSession).where(LoginSession.expires_at < datetime.now()))
    db.add(LoginSession(token_hash=_digest(token), user_id=user.id, csrf_token=csrf,
                        expires_at=datetime.now() + timedelta(hours=SESSION_HOURS)))
    db.add(AuditLog(user_id=user.id, action="login", entity_type="user", entity_id=str(user.id)))
    db.commit()
    response.set_cookie(COOKIE, token, httponly=True, samesite="lax", secure=COOKIE_SECURE,
                        max_age=SESSION_HOURS * 3600)
    return {"name": user.name, "role": user.role, "csrf_token": csrf}


@router.get("/me", dependencies=[Depends(authenticate)])
def me(who: dict = Depends(identity.current)):
    return {k: who[k] for k in ("name", "role", "csrf_token")}


@router.post("/logout", dependencies=[Depends(authenticate)])
def logout(request: Request, response: Response, db: Session = Depends(session)):
    db.execute(delete(LoginSession).where(LoginSession.token_hash == _digest(request.cookies[COOKIE])))
    db.commit()
    response.delete_cookie(COOKIE)
    return {"ok": True}
