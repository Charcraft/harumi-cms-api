from __future__ import annotations

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.idempotency import lookup_idempotency, store_idempotency
from app.core.security import optional_idempotency_key, require_admin
from app.db.database import get_db
from app.db.models import Template, User
from app.schemas.template import (
    TargetType,
    TemplateCreate,
    TemplateDeleteRequest,
    TemplateDeleteResponse,
    TemplateListResponse,
    TemplateOut,
    TemplateUpdate,
)
from app.services import cms_core_service

router = APIRouter(prefix="/api/v1/templates", tags=["CMS Core — Plantillas"])


@router.get("", response_model=TemplateListResponse, summary="Listar plantillas registradas")
def list_templates(
    target_type: TargetType | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> TemplateListResponse:
    q = db.query(Template)
    if target_type:
        q = q.filter(Template.target_type == target_type)
    if cursor:
        q = q.filter(Template.template_id > cursor)
    rows = q.order_by(Template.template_id.asc()).limit(limit + 1).all()
    next_cursor = rows[-1].template_id if len(rows) > limit else None
    items = [cms_core_service.template_to_out(r) for r in rows[:limit]]
    return TemplateListResponse(items=items, next_cursor=next_cursor)


@router.post("", response_model=TemplateOut, status_code=201, summary="Crear plantilla (con Idempotency-Key)")
def create_template(
    payload: TemplateCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
    idem_key: str | None = Depends(optional_idempotency_key),
):
    cached = lookup_idempotency(db, idem_key, "POST", "/api/v1/templates")
    if cached:
        return JSONResponse(status_code=cached[0], content=cached[1])
    out = cms_core_service.create_template(db, payload, actor=user.email)
    store_idempotency(db, idem_key, "POST", "/api/v1/templates", 201, out.model_dump(mode="json"))
    return out


@router.put("/{template_id}", response_model=TemplateOut, summary="Actualizar plantilla existente")
def update_template(
    template_id: str,
    payload: TemplateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> TemplateOut:
    return cms_core_service.update_template(db, template_id, payload, actor=user.email)


@router.delete("/{template_id}", response_model=TemplateDeleteResponse, summary="Eliminar plantilla con reasignacion hibrida")
def delete_template(
    template_id: str,
    payload: TemplateDeleteRequest | None = Body(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> TemplateDeleteResponse:
    fallback_id = payload.fallback_template_id if payload else None
    result = cms_core_service.delete_template(db, template_id, fallback_id, actor=user.email)
    return TemplateDeleteResponse(**result)
