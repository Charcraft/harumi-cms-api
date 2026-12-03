from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.database import get_db
from app.db.models import User
from app.schemas.blog import (
    BlogCommentCreate,
    BlogCommentModerate,
    BlogCommentOut,
    BlogPostCreate,
    BlogPostOut,
    BlogPostStatus,
    BlogPostUpdate,
)
from app.services import blog_service, cms_core_service

router = APIRouter(prefix="/api/v1/blog", tags=["Sitio 2 — Blog Personal (Harumi.Dev)"])


@router.get("/posts", response_model=list[BlogPostOut], summary="Listar publicaciones del blog con filtros")
def list_posts(
    status: BlogPostStatus | None = Query(default=None),
    destacado: bool | None = Query(default=None),
    categoria: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[BlogPostOut]:
    return blog_service.list_posts(db, status=status, destacado=destacado, categoria=categoria, search=search)


@router.post("/posts", response_model=BlogPostOut, status_code=201, summary="Crear publicacion del blog")
def create_post(
    payload: BlogPostCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> BlogPostOut:
    return blog_service.create_post(db, payload, actor=user.email)


@router.put("/posts/{post_id}", response_model=BlogPostOut, summary="Actualizar publicacion del blog")
def update_post(
    post_id: str,
    payload: BlogPostUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> BlogPostOut:
    return blog_service.update_post(db, post_id, payload, actor=user.email)


@router.delete("/posts/{post_id}", status_code=204, summary="Eliminar publicacion del blog")
def delete_post(
    post_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> Response:
    blog_service.delete_post(db, post_id, actor=user.email)
    return Response(status_code=204)


@router.post("/posts/audit-preview", summary="Auditar ortografia, longitud y SEO de un borrador antes de publicar")
def audit_post_preview(payload: BlogPostCreate, user: User = Depends(require_admin)):
    blocks = [
        {"block_id": "title", "block_type": "HEADING", "content_payload": {"text": payload.titulo}},
        {"block_id": "cover", "block_type": "IMAGE", "content_payload": {"url": payload.imagen, "alt": payload.titulo}},
        {"block_id": "body", "block_type": "PARAGRAPH", "content_payload": {"text": payload.contenido}},
    ]
    contract = [{"field_key": "categoria", "expected_type": "STRING", "is_required": True}]
    report = cms_core_service.run_editorial_audit(payload.titulo, blocks, {"categoria": payload.categoria}, contract)
    return report


@router.get("/comments", response_model=list[BlogCommentOut], summary="Listar todos los comentarios del blog")
def list_comments(db: Session = Depends(get_db)) -> list[BlogCommentOut]:
    return blog_service.list_comments(db, only_approved=False)


@router.post("/comments", response_model=BlogCommentOut, status_code=201, summary="Crear comentario desde el panel")
def create_comment(
    payload: BlogCommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> BlogCommentOut:
    return blog_service.create_comment(db, payload, actor=user.email)


@router.patch("/comments/{comment_id}", response_model=BlogCommentOut, summary="Aprobar u ocultar un comentario")
def moderate_comment(
    comment_id: str,
    payload: BlogCommentModerate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> BlogCommentOut:
    return blog_service.moderate_comment(db, comment_id, payload.approved, actor=user.email)


@router.delete("/comments/{comment_id}", status_code=204, summary="Eliminar comentario")
def delete_comment(
    comment_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> Response:
    blog_service.delete_comment(db, comment_id, actor=user.email)
    return Response(status_code=204)
