from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.problems import ProblemDetailError
from app.db.database import get_db
from app.db.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt, expected_hex = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_token(subject: str, role: str, token_type: str = "access", email: str | None = None) -> tuple[str, int]:
    now = datetime.now(timezone.utc)
    if token_type == "refresh":
        delta = timedelta(days=settings.JWT_REFRESH_DAYS)
    else:
        delta = timedelta(minutes=settings.JWT_ACCESS_MINUTES)
    exp = now + delta
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "email": email,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, int(delta.total_seconds())


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise ProblemDetailError(
            status=401,
            title="Token expirado",
            detail="Tu sesion ha expirado. Inicia sesion nuevamente o renueva tu token.",
            error_type="https://harumi.dev/problems/token-expired",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise ProblemDetailError(
            status=401,
            title="Token invalido",
            detail="El token Bearer enviado no es valido.",
            error_type="https://harumi.dev/problems/token-invalid",
        ) from exc
    if payload.get("type") != expected_type:
        raise ProblemDetailError(
            status=401,
            title="Tipo de token incorrecto",
            detail=f"Se esperaba un token de tipo '{expected_type}'.",
            error_type="https://harumi.dev/problems/token-type",
        )
    return payload


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise ProblemDetailError(
            status=401,
            title="Autenticacion requerida",
            detail="Incluye el encabezado Authorization: Bearer <access_token>.",
            error_type="https://harumi.dev/problems/auth-required",
        )
    payload = decode_token(credentials.credentials, expected_type="access")
    user = db.get(User, payload["sub"])
    if not user and payload.get("email"):
        user = db.query(User).filter(User.email == payload["email"]).first()
    if not user or not user.is_active:
        raise ProblemDetailError(
            status=401,
            title="Usuario no valido",
            detail="La cuenta asociada al token ya no se encuentra activa.",
            error_type="https://harumi.dev/problems/user-inactive",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role not in ("ADMIN", "EDITOR"):
        raise ProblemDetailError(
            status=403,
            title="Permisos insuficientes",
            detail="Se requiere rol EDITOR o ADMIN para realizar esta operacion.",
            error_type="https://harumi.dev/problems/forbidden",
        )
    return user


def optional_idempotency_key(idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> str | None:
    return idempotency_key.strip() if idempotency_key else None
