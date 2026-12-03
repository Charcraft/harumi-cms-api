from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.ids import slugify, uuidv7
from app.core.problems import ProblemDetailError
from app.db.models import BlogComment, BlogPost, Document, Template
from app.schemas.blog import BlogCommentCreate, BlogCommentOut, BlogPostCreate, BlogPostOut, BlogPostUpdate
from app.services.cms_core_service import log_audit


def _today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def post_to_out(p: BlogPost) -> BlogPostOut:
    return BlogPostOut(
        id=p.id,
        legacy_id=p.legacy_id,
        slug=p.slug,
        titulo=p.titulo,
        contenido=p.contenido,
        imagen=p.imagen,
        categoria=p.categoria,
        tags=json.loads(p.tags_json),
        fecha=p.fecha,
        destacado=p.destacado,
        status=p.status,  # type: ignore[arg-type]
        document_id=p.document_id,
        views_count=p.views_count,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


def comment_to_out(c: BlogComment) -> BlogCommentOut:
    return BlogCommentOut(
        id=c.id,
        legacy_id=c.legacy_id,
        post_id=c.post_id,
        autor=c.autor,
        texto=c.texto,
        fecha=c.fecha,
        approved=c.approved,
        created_at=c.created_at,
    )


def list_posts(
    db: Session,
    status: str | None = None,
    destacado: bool | None = None,
    categoria: str | None = None,
    search: str | None = None,
) -> list[BlogPostOut]:
    q = db.query(BlogPost)
    if status:
        q = q.filter(BlogPost.status == status)
    if destacado is not None:
        q = q.filter(BlogPost.destacado.is_(destacado))
    if categoria:
        q = q.filter(BlogPost.categoria == categoria)
    rows = q.order_by(BlogPost.fecha.desc(), BlogPost.created_at.desc()).all()
    if search:
        term = search.strip().lower()
        rows = [r for r in rows if term in r.titulo.lower() or term in r.contenido.lower() or term in r.categoria.lower()]
    return [post_to_out(r) for r in rows]


def _unique_slug(db: Session, base: str, exclude_id: str | None = None) -> str:
    candidate = slugify(base)
    idx = 2
    while True:
        q = db.query(BlogPost).filter(BlogPost.slug == candidate)
        if exclude_id:
            q = q.filter(BlogPost.id != exclude_id)
        if not q.first():
            return candidate
        candidate = f"{slugify(base)}-{idx}"
        idx += 1


def create_post(db: Session, payload: BlogPostCreate, actor: str) -> BlogPostOut:
    max_legacy = db.query(BlogPost).order_by(BlogPost.legacy_id.desc()).first()
    next_legacy = (max_legacy.legacy_id + 1) if max_legacy else 1
    slug = _unique_slug(db, payload.titulo)

    # Also mirror into CMS Core Document for full traceability
    blog_tpl = db.query(Template).filter(Template.target_type == "DEV_BLOG").first() or db.query(Template).first()
    doc_id = None
    if blog_tpl:
        doc_id = uuidv7()
        doc_slug = f"blog-{slug}"
        if db.query(Document).filter(Document.slug == doc_slug).first():
            doc_slug = f"blog-{slug}-{next_legacy}"
        db.add(
            Document(
                document_id=doc_id,
                slug=doc_slug,
                title=payload.titulo.strip(),
                content_type="DEV_BLOG",
                status=payload.status,
                template_id=blog_tpl.template_id,
                frozen_template_json=json.dumps(
                    {"name": blog_tpl.name, "allow_published_edit": True, "metadata_contract": json.loads(blog_tpl.metadata_contract_json)},
                    ensure_ascii=False,
                )
                if payload.status == "PUBLICADO"
                else None,
                metadata_values_json=json.dumps(
                    {"categoria": payload.categoria, "reading_time": max(1, len(payload.contenido.split()) // 30), "featured": payload.destacado},
                    ensure_ascii=False,
                ),
                canvas_blocks_json=json.dumps(
                    [
                        {"block_id": uuidv7(), "block_type": "HEADING", "order_index": 1, "content_payload": {"text": payload.titulo.strip()}},
                        {"block_id": uuidv7(), "block_type": "IMAGE", "order_index": 2, "content_payload": {"url": payload.imagen, "alt": payload.titulo.strip()}},
                        {"block_id": uuidv7(), "block_type": "PARAGRAPH", "order_index": 3, "content_payload": {"text": payload.contenido.strip()}},
                    ],
                    ensure_ascii=False,
                ),
                published_at=datetime.now(timezone.utc) if payload.status == "PUBLICADO" else None,
            )
        )

    post = BlogPost(
        id=uuidv7(),
        legacy_id=next_legacy,
        slug=slug,
        titulo=payload.titulo.strip(),
        contenido=payload.contenido.strip(),
        imagen=payload.imagen.strip() or "/site/imagenes/perfil.jpeg",
        categoria=payload.categoria.strip() or "General",
        tags_json=json.dumps([t.strip() for t in payload.tags if t.strip()], ensure_ascii=False),
        fecha=payload.fecha or _today_str(),
        destacado=payload.destacado,
        status=payload.status,
        document_id=doc_id,
    )
    db.add(post)
    log_audit(db, actor, "BLOG_POST_CREATED", "BlogPost", post.id, post.titulo)
    db.commit()
    db.refresh(post)
    return post_to_out(post)


def _find_post(db: Session, post_ref: str) -> BlogPost:
    row = db.get(BlogPost, post_ref)
    if not row and post_ref.isdigit():
        row = db.query(BlogPost).filter(BlogPost.legacy_id == int(post_ref)).first()
    if not row:
        raise ProblemDetailError(status=404, title="Publicacion no encontrada", detail=f"No existe la publicacion '{post_ref}'.")
    return row


def update_post(db: Session, post_ref: str, payload: BlogPostUpdate, actor: str) -> BlogPostOut:
    post = _find_post(db, post_ref)
    if payload.titulo is not None:
        post.titulo = payload.titulo.strip()
        post.slug = _unique_slug(db, post.titulo, exclude_id=post.id)
    if payload.contenido is not None:
        post.contenido = payload.contenido.strip()
    if payload.imagen is not None:
        post.imagen = payload.imagen.strip() or "/site/imagenes/perfil.jpeg"
    if payload.categoria is not None:
        post.categoria = payload.categoria.strip() or "General"
    if payload.tags is not None:
        post.tags_json = json.dumps([t.strip() for t in payload.tags if t.strip()], ensure_ascii=False)
    if payload.fecha is not None:
        post.fecha = payload.fecha
    if payload.destacado is not None:
        post.destacado = payload.destacado
    if payload.status is not None:
        post.status = payload.status
    post.updated_at = datetime.now(timezone.utc)

    # Sync mirrored CMS Core document if present
    if post.document_id:
        doc = db.get(Document, post.document_id)
        if doc:
            doc.title = post.titulo
            doc.status = post.status
            doc.updated_at = post.updated_at
            if post.status == "PUBLICADO" and not doc.published_at:
                doc.published_at = post.updated_at

    log_audit(db, actor, "BLOG_POST_UPDATED", "BlogPost", post.id, f"{post.titulo} [{post.status}]")
    db.commit()
    db.refresh(post)
    return post_to_out(post)


def delete_post(db: Session, post_ref: str, actor: str) -> None:
    post = _find_post(db, post_ref)
    db.delete(post)
    log_audit(db, actor, "BLOG_POST_DELETED", "BlogPost", post.id, post.titulo)
    db.commit()


def list_comments(db: Session, only_approved: bool = False) -> list[BlogCommentOut]:
    q = db.query(BlogComment)
    if only_approved:
        q = q.filter(BlogComment.approved.is_(True))
    rows = q.order_by(BlogComment.created_at.desc()).all()
    return [comment_to_out(r) for r in rows]


def create_comment(db: Session, payload: BlogCommentCreate, actor: str = "visitante") -> BlogCommentOut:
    max_legacy = db.query(BlogComment).order_by(BlogComment.legacy_id.desc()).first()
    next_legacy = (max_legacy.legacy_id + 1) if max_legacy else 1
    row = BlogComment(
        id=uuidv7(),
        legacy_id=next_legacy,
        post_id=payload.post_id,
        autor=(payload.autor or "Invitado").strip() or "Invitado",
        texto=payload.texto.strip(),
        fecha=_today_str(),
        approved=True,
    )
    db.add(row)
    log_audit(db, actor, "COMMENT_CREATED", "BlogComment", row.id, row.autor)
    db.commit()
    db.refresh(row)
    return comment_to_out(row)


def moderate_comment(db: Session, comment_ref: str, approved: bool, actor: str) -> BlogCommentOut:
    row = db.get(BlogComment, comment_ref)
    if not row and comment_ref.isdigit():
        row = db.query(BlogComment).filter(BlogComment.legacy_id == int(comment_ref)).first()
    if not row:
        raise ProblemDetailError(status=404, title="Comentario no encontrado", detail=f"No existe el comentario '{comment_ref}'.")
    row.approved = approved
    log_audit(db, actor, "COMMENT_MODERATED", "BlogComment", row.id, f"approved={approved}")
    db.commit()
    db.refresh(row)
    return comment_to_out(row)


def delete_comment(db: Session, comment_ref: str, actor: str) -> None:
    row = db.get(BlogComment, comment_ref)
    if not row and comment_ref.isdigit():
        row = db.query(BlogComment).filter(BlogComment.legacy_id == int(comment_ref)).first()
    if not row:
        raise ProblemDetailError(status=404, title="Comentario no encontrado", detail=f"No existe el comentario '{comment_ref}'.")
    db.delete(row)
    log_audit(db, actor, "COMMENT_DELETED", "BlogComment", row.id, row.autor)
    db.commit()
