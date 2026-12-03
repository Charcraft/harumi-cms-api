from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.problems import ProblemDetailError
from app.core.security import create_token, decode_token, get_current_user, verify_password
from app.db.database import get_db
from app.db.models import User
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserProfileOut

router = APIRouter(prefix="/api/v1/auth", tags=["Autenticacion (JWT)"])


@router.post("/login", response_model=TokenResponse, summary="Iniciar sesion y obtener tokens JWT")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise ProblemDetailError(
            status=401,
            title="Credenciales invalidas",
            detail="El correo o la contraseña son incorrectos.",
            error_type="https://harumi.dev/problems/invalid-credentials",
        )
    access, expires_in = create_token(user.id, user.role, "access", email=user.email)
    refresh, _ = create_token(user.id, user.role, "refresh", email=user.email)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=expires_in,
        user=UserProfileOut(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            avatar_url=user.avatar_url,
        ),
    )


@router.post("/refresh", response_model=TokenResponse, summary="Renovar token de acceso con refresh token")
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    claims = decode_token(payload.refresh_token, expected_type="refresh")
    user = db.get(User, claims["sub"])
    if not user and claims.get("email"):
        user = db.query(User).filter(User.email == claims["email"]).first()
    if not user or not user.is_active:
        raise ProblemDetailError(status=401, title="Usuario inactivo", detail="No se puede renovar la sesion.")
    access, expires_in = create_token(user.id, user.role, "access", email=user.email)
    new_refresh, _ = create_token(user.id, user.role, "refresh", email=user.email)
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        expires_in=expires_in,
        user=UserProfileOut(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            avatar_url=user.avatar_url,
        ),
    )


@router.get("/me", response_model=UserProfileOut, summary="Consultar usuario autenticado")
def me(user: User = Depends(get_current_user)) -> UserProfileOut:
    return UserProfileOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        avatar_url=user.avatar_url,
    )
