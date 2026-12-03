from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.database import get_db
from app.db.models import AuditLog, Document, Template, User
from app.services import blog_service, cms_core_service, landing_service, media_service

router = APIRouter(prefix="/api/v1/tools", tags=["Herramientas y Respaldo"])


@router.get("/backup", summary="Exportar respaldo JSON completo de Landing, Blog, Plantillas y Medios")
def export_full_backup(
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "exported_by": user.email,
        "cms_version": "1.0.0",
        "landing": landing_service.get_landing_snapshot(db, only_visible=False).model_dump(mode="json"),
        "blog": {
            "posts": [p.model_dump(mode="json") for p in blog_service.list_posts(db)],
            "comments": [c.model_dump(mode="json") for c in blog_service.list_comments(db)],
        },
        "templates": [cms_core_service.template_to_out(t).model_dump(mode="json") for t in db.query(Template).all()],
        "documents": [cms_core_service.document_to_out(d).model_dump(mode="json") for d in db.query(Document).all()],
        "media": [m.model_dump(mode="json") for m in media_service.list_media(db)],
    }


@router.get("/audit-logs", summary="Consultar bitacora reciente de cambios realizados en el CMS")
def get_audit_logs(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "actor": r.actor,
            "action": r.action,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "detail": r.detail,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
