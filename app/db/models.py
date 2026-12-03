from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(24), default="ADMIN", nullable=False)  # ADMIN | EDITOR | AUTHOR
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    avatar_url: Mapped[str] = mapped_column(String(500), default="/site/imagenes/perfil.jpeg")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Template(Base):
    """Entidad Template del contrato cms-core-api."""
    __tablename__ = "templates"

    template_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)  # LANDING_CV | DEV_BLOG
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_published_edit: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_contract_json: Mapped[str] = mapped_column(Text, nullable=False)
    layout_structure_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Document(Base):
    """Entidad Document del contrato cms-core-api (BORRADOR -> EN_REVISION -> PUBLICADO -> ARCHIVADO)."""
    __tablename__ = "documents"

    document_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)  # LANDING_CV | DEV_BLOG
    status: Mapped[str] = mapped_column(String(24), default="BORRADOR", nullable=False)
    template_id: Mapped[str] = mapped_column(String(36), ForeignKey("templates.template_id"), nullable=False)
    frozen_template_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_values_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    canvas_blocks_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    latest_review_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LandingProfile(Base):
    """Configuracion editable del Hero, Navegacion, SEO, Footer y Tema de landing web."""
    __tablename__ = "landing_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    logo_primary: Mapped[str] = mapped_column(String(60), default="Harumi", nullable=False)
    logo_accent: Mapped[str] = mapped_column(String(60), default=".Dev", nullable=False)
    hero_greeting: Mapped[str] = mapped_column(String(120), nullable=False)
    hero_name: Mapped[str] = mapped_column(String(160), nullable=False)
    hero_title: Mapped[str] = mapped_column(String(240), nullable=False)
    hero_description: Mapped[str] = mapped_column(Text, nullable=False)
    cta_text: Mapped[str] = mapped_column(String(80), nullable=False)
    cta_href: Mapped[str] = mapped_column(String(180), default="#proyectos", nullable=False)
    profile_image: Mapped[str] = mapped_column(String(500), nullable=False)
    blog_author_name: Mapped[str] = mapped_column(String(140), nullable=False)
    blog_author_role: Mapped[str] = mapped_column(String(180), nullable=False)
    footer_text: Mapped[str] = mapped_column(String(300), nullable=False)
    seo_title: Mapped[str] = mapped_column(String(200), nullable=False)
    seo_description: Mapped[str] = mapped_column(Text, nullable=False)
    accent_color: Mapped[str] = mapped_column(String(24), default="#FFB6C1", nullable=False)
    title_lilac_color: Mapped[str] = mapped_column(String(24), default="#9D8BB0", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class LandingSkill(Base):
    __tablename__ = "landing_skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    icon_url: Mapped[str] = mapped_column(String(500), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="Lenguaje", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LandingProject(Base):
    __tablename__ = "landing_projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    technologies_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    repo_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    demo_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LandingEvent(Base):
    __tablename__ = "landing_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tag: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    event_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LandingCertification(Base):
    __tablename__ = "landing_certifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    issuer: Mapped[str] = mapped_column(String(160), nullable=False)
    year: Mapped[str] = mapped_column(String(20), nullable=False)
    credential_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BlogPost(Base):
    __tablename__ = "blog_posts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    legacy_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    imagen: Mapped[str] = mapped_column(String(500), nullable=False)
    categoria: Mapped[str] = mapped_column(String(80), default="General", nullable=False)
    tags_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    fecha: Mapped[str] = mapped_column(String(20), nullable=False)
    destacado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="PUBLICADO", nullable=False)  # BORRADOR | EN_REVISION | PUBLICADO | ARCHIVADO
    document_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class BlogComment(Base):
    __tablename__ = "blog_comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    legacy_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    post_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    autor: Mapped[str] = mapped_column(String(120), nullable=False)
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    fecha: Mapped[str] = mapped_column(String(20), nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    filename: Mapped[str] = mapped_column(String(240), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[str] = mapped_column(String(240), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(80), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="gallery", nullable=False)  # gallery | upload
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MetricEvent(Base):
    """Eventos reales de la 2a API logica: Metrics API (trafico Landing vs Blog y retencion)."""
    __tablename__ = "metric_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    site_slug: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # landing | blog
    document_id: Mapped[str | None] = mapped_column(String(36), index=True, nullable=True)
    path: Mapped[str] = mapped_column(String(260), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), default="pageview", nullable=False)  # pageview | click | read
    visitor_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    dwell_seconds: Mapped[int] = mapped_column(Integer, default=90, nullable=False)
    bounced: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    converted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    referrer: Mapped[str] = mapped_column(String(120), default="directo", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    id: Mapped[str] = mapped_column(String(260), primary_key=True)
    key: Mapped[str] = mapped_column(String(128), nullable=False)
    method: Mapped[str] = mapped_column(String(12), nullable=False)
    path: Mapped[str] = mapped_column(String(180), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor: Mapped[str] = mapped_column(String(160), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(60), nullable=False)
    detail: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
