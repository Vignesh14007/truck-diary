import os
import re
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from backend.db import get_session
from backend.models import User

JWT_ALGORITHM = "HS256"
TOKEN_DAYS = 7
PIN_RE = re.compile(r"^\d{4}$")

bearer = HTTPBearer(auto_error=False)


def _secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is not set")
    return secret


def validate_pin(pin: str) -> str:
    if not isinstance(pin, str) or not PIN_RE.fullmatch(pin):
        raise ValueError("PIN must be exactly 4 digits")
    return pin


def hash_pin(pin: str) -> str:
    validate_pin(pin)
    return bcrypt.hashpw(pin.encode(), bcrypt.gensalt()).decode()


def verify_pin(pin: str, pin_hash: str) -> bool:
    if not isinstance(pin, str) or not PIN_RE.fullmatch(pin):
        return False
    return bcrypt.checkpw(pin.encode(), pin_hash.encode())


def create_token(user: User) -> str:
    payload = {
        "user_id": user.id,
        "role": user.role,
        "company_id": user.company_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS),
    }
    return jwt.encode(payload, _secret(), algorithm=JWT_ALGORITHM)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not logged in",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    try:
        payload = jwt.decode(creds.credentials, _secret(), algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise unauthorized
    user = session.get(User, payload.get("user_id"))
    if user is None or user.company_id != payload.get("company_id"):
        raise unauthorized
    return user


def require_owner(user: User = Depends(get_current_user)) -> User:
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Owners only")
    return user


def require_driver(user: User = Depends(get_current_user)) -> User:
    if user.role != "driver":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Drivers only")
    return user
