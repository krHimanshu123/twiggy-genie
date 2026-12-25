import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .core.config import settings
from .db import get_db
from .models import User

ph = PasswordHasher()
# Evaluator profiles have no password credential. This is never a valid Argon2 hash.
PASSWORD_DISABLED = "!"


def hash_password(password: str) -> str:
    return ph.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    if encoded == PASSWORD_DISABLED:
        return False
    try:
        return ph.verify(encoded, password)
    except Exception:
        return False


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def issue_token(user_id: int) -> str:
    payload = {"sub": str(user_id), "exp": int((datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)).timestamp()), "jti": secrets.token_urlsafe(12)}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64(hmac.new(settings.jwt_secret.encode(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def validate_token(token: str) -> int:
    try:
        body, sig = token.split(".", 1)
        expected = _b64(hmac.new(settings.jwt_secret.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            raise ValueError
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if int(payload["exp"]) <= int(datetime.now(timezone.utc).timestamp()):
            raise ValueError
        return int(payload["sub"])
    except Exception as exc:
        raise HTTPException(status_code=401, detail={"code": "invalid_token", "message": "The bearer token is invalid or expired."}) from exc


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail={"code": "missing_token", "message": "A Bearer token is required."})
    user = db.get(User, validate_token(header.split(" ", 1)[1].strip()))
    if user is None:
        raise HTTPException(status_code=401, detail={"code": "invalid_token", "message": "The bearer token is invalid."})
    return user
