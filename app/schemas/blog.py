from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

BlogPostStatus = Literal["BORRADOR", "EN_REVISION", "PUBLICADO", "ARCHIVADO"]


class BlogPostCreate(BaseModel):
    titulo: str = Field(..., min_length=3, max_length=200)
    contenido: str = Field(..., min_length=10, max_length=10000)
    imagen: str = Field(default="/site/imagenes/perfil.jpeg", max_length=500)
    categoria: str = Field(default="General", max_length=80)
    tags: list[str] = Field(default_factory=list)
    fecha: str | None = None
    destacado: bool = False
    status: BlogPostStatus = "PUBLICADO"


class BlogPostUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=3, max_length=200)
    contenido: str | None = Field(default=None, min_length=10, max_length=10000)
    imagen: str | None = Field(default=None, max_length=500)
    categoria: str | None = Field(default=None, max_length=80)
    tags: list[str] | None = None
    fecha: str | None = None
    destacado: bool | None = None
    status: BlogPostStatus | None = None


class BlogPostOut(BaseModel):
    id: str
    legacy_id: int
    slug: str
    titulo: str
    contenido: str
    imagen: str
    categoria: str
    tags: list[str]
    fecha: str
    destacado: bool
    status: BlogPostStatus
    document_id: str | None = None
    views_count: int
    created_at: datetime
    updated_at: datetime


class BlogCommentCreate(BaseModel):
    autor: str = Field(default="Invitado", max_length=120)
    texto: str = Field(..., min_length=2, max_length=1000)
    post_id: str | None = None


class BlogCommentModerate(BaseModel):
    approved: bool


class BlogCommentOut(BaseModel):
    id: str
    legacy_id: int
    post_id: str | None = None
    autor: str
    texto: str
    fecha: str
    approved: bool
    created_at: datetime
