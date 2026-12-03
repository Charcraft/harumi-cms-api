from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.blog import BlogCommentCreate, BlogCommentOut, BlogPostOut
from app.schemas.landing import LandingFullSnapshot
from app.services import blog_service, landing_service

router = APIRouter(tags=["Entrega Publica — Sitios de Harumi"])


@router.get("/api/v1/public/landing", response_model=LandingFullSnapshot, summary="Contenido publicado de la Landing Profesional")
def public_landing(db: Session = Depends(get_db)) -> LandingFullSnapshot:
    return landing_service.get_landing_snapshot(db, only_visible=True)


@router.get("/api/v1/public/blog", summary="Contenido publicado del Blog Personal (perfil, carrusel, posts y comentarios)")
def public_blog(db: Session = Depends(get_db)):
    profile = landing_service.get_profile(db)
    posts = blog_service.list_posts(db, status="PUBLICADO")
    featured = [p for p in posts if p.destacado] or posts[:3]
    comments = blog_service.list_comments(db, only_approved=True)
    return {
        "profile": profile,
        "featured": featured,
        "posts": posts,
        "comments": comments,
    }


@router.post("/api/v1/public/comments", response_model=BlogCommentOut, status_code=201, summary="Publicar comentario desde el blog publico")
def public_create_comment(payload: BlogCommentCreate, db: Session = Depends(get_db)) -> BlogCommentOut:
    return blog_service.create_comment(db, payload, actor="visitante-publico")


# Compatibilidad directa con harumi-dev-blog original (/api/posts y /api/comentarios)
@router.get("/api/posts", response_model=list[BlogPostOut], summary="Compatibilidad legacy: listar publicaciones publicadas")
def legacy_list_posts(db: Session = Depends(get_db)) -> list[BlogPostOut]:
    return blog_service.list_posts(db, status="PUBLICADO")


@router.get("/api/comentarios", response_model=list[BlogCommentOut], summary="Compatibilidad legacy: listar comentarios aprobados")
def legacy_list_comments(db: Session = Depends(get_db)) -> list[BlogCommentOut]:
    return blog_service.list_comments(db, only_approved=True)


@router.post("/api/comentarios", response_model=BlogCommentOut, status_code=201, summary="Compatibilidad legacy: crear comentario publico")
def legacy_create_comment(payload: BlogCommentCreate, db: Session = Depends(get_db)) -> BlogCommentOut:
    return blog_service.create_comment(db, payload, actor="visitante-blog")


@router.delete("/api/comentarios/{comment_id}", status_code=204, include_in_schema=False)
def legacy_delete_comment_noop() -> Response:
    return Response(status_code=401)
