from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.idempotency import lookup_idempotency, store_idempotency
from app.core.problems import ProblemDetailError
from app.core.security import optional_idempotency_key, require_admin
from app.db.database import SessionLocal, get_db
from app.db.models import Document, User
from app.schemas.document import (
    ContentType,
    DocumentCreate,
    DocumentListResponse,
    DocumentOut,
    DocumentPublishRequest,
    DocumentStatus,
    DocumentUpdate,
    ReviewReportIn,
)
from app.schemas.metrics import DocumentMetricsOut
from app.services import cms_core_service, metrics_service

router = APIRouter(prefix="/api/v1/documents", tags=["CMS Core — Documentos y Flujo Editorial"])


@router.get("", response_model=DocumentListResponse, summary="Listar documentos con filtros por tipo y estado")
def list_documents(
    content_type: ContentType | None = Query(default=None),
    status: DocumentStatus | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    cursor: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    q = db.query(Document)
    if content_type:
        q = q.filter(Document.content_type == content_type)
    if status:
        q = q.filter(Document.status == status)
    total = q.count()
    if cursor:
        q = q.filter(Document.document_id > cursor)
    rows = q.order_by(Document.updated_at.desc()).limit(limit + 1).all()
    next_cursor = rows[-1].document_id if len(rows) > limit else None
    return DocumentListResponse(
        items=[cms_core_service.document_to_out(r) for r in rows[:limit]],
        total=total,
        next_cursor=next_cursor,
    )


@router.post("", response_model=DocumentOut, status_code=201, summary="Crear documento en estado BORRADOR")
def create_document(
    payload: DocumentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
    idem_key: str | None = Depends(optional_idempotency_key),
):
    cached = lookup_idempotency(db, idem_key, "POST", "/api/v1/documents")
    if cached:
        return JSONResponse(status_code=cached[0], content=cached[1])
    out = cms_core_service.create_document(db, payload, actor=user.email)
    store_idempotency(db, idem_key, "POST", "/api/v1/documents", 201, out.model_dump(mode="json"))
    return out


@router.get("/{document_id}", response_model=DocumentOut, summary="Obtener documento individual (con ETag)")
def get_document(document_id: str, response: Response, db: Session = Depends(get_db)) -> DocumentOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    response.headers["ETag"] = f'"v{doc.version}"'
    return cms_core_service.document_to_out(doc)


@router.put("/{document_id}", summary="Editar lienzo y metadatos respetando allow_published_edit")
def update_document(
    document_id: str,
    payload: DocumentUpdate,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    out, recompilation = cms_core_service.update_document(db, document_id, payload, actor=user.email)
    response.headers["ETag"] = f'"v{out.version}"'
    return {
        **out.model_dump(mode="json"),
        "recompilation_triggered": recompilation,
    }


@router.post("/{document_id}/submit-review", response_model=DocumentOut, summary="Enviar documento a revision editorial")
def submit_review(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
    idem_key: str | None = Depends(optional_idempotency_key),
):
    path = f"/api/v1/documents/{document_id}/submit-review"
    cached = lookup_idempotency(db, idem_key, "POST", path)
    if cached:
        return JSONResponse(status_code=cached[0], content=cached[1])
    out = cms_core_service.submit_document_review(db, document_id, actor=user.email)
    store_idempotency(db, idem_key, "POST", path, 200, out.model_dump(mode="json"), ttl_hours=1)
    return out


@router.post("/{document_id}/review-report", response_model=DocumentOut, summary="Callback para recibir dictamen del agente revisor")
def review_report(
    document_id: str,
    payload: ReviewReportIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
    idem_key: str | None = Depends(optional_idempotency_key),
):
    path = f"/api/v1/documents/{document_id}/review-report"
    cached = lookup_idempotency(db, idem_key, "POST", path)
    if cached:
        return JSONResponse(status_code=cached[0], content=cached[1])
    out = cms_core_service.receive_review_report(db, document_id, payload, actor=user.email)
    store_idempotency(db, idem_key, "POST", path, 200, out.model_dump(mode="json"))
    return out


@router.post("/{document_id}/publish", response_model=DocumentOut, summary="Publicar documento y congelar plantilla (frozen_template)")
def publish_document(
    document_id: str,
    payload: DocumentPublishRequest = DocumentPublishRequest(),
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
    idem_key: str | None = Depends(optional_idempotency_key),
):
    path = f"/api/v1/documents/{document_id}/publish"
    cached = lookup_idempotency(db, idem_key, "POST", path)
    if cached:
        return JSONResponse(status_code=cached[0], content=cached[1])
    out = cms_core_service.publish_document(db, document_id, payload.override_review_warnings, actor=user.email)
    store_idempotency(db, idem_key, "POST", path, 200, out.model_dump(mode="json"))
    return out


@router.post("/{document_id}/archive", response_model=DocumentOut, summary="Archivar definitivamente un documento publicado")
def archive_document(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
    idem_key: str | None = Depends(optional_idempotency_key),
):
    path = f"/api/v1/documents/{document_id}/archive"
    cached = lookup_idempotency(db, idem_key, "POST", path)
    if cached:
        return JSONResponse(status_code=cached[0], content=cached[1])
    out = cms_core_service.archive_document(db, document_id, actor=user.email)
    store_idempotency(db, idem_key, "POST", path, 200, out.model_dump(mode="json"))
    return out


@router.delete("/{document_id}", status_code=204, summary="Eliminacion fisica de borrador (prohibido en PUBLICADO/ARCHIVADO)")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> Response:
    cms_core_service.delete_document(db, document_id, actor=user.email)
    return Response(status_code=204)


@router.get("/{document_id}/metrics", response_model=DocumentMetricsOut, summary="Pasamanos de metricas analiticas por documento")
def get_document_metrics(document_id: str, db: Session = Depends(get_db)) -> DocumentMetricsOut:
    return metrics_service.get_document_metrics(db, document_id)


@router.websocket("/{document_id}/live-preview")
async def live_preview_ws(websocket: WebSocket, document_id: str) -> None:
    """Canal WebSocket bidireccional para vista previa en tiempo real (especificacion CMS Core)."""
    db = SessionLocal()
    try:
        doc = db.get(Document, document_id)
        if not doc or doc.status == "ARCHIVADO":
            await websocket.close(code=1008)
            return
        if doc.status == "PUBLICADO":
            frozen = json.loads(doc.frozen_template_json or "{}")
            if not frozen.get("allow_published_edit", False):
                await websocket.close(code=1008)
                return
    finally:
        db.close()

    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_json()
            blocks = raw.get("delta_canvas_blocks", [])
            html_parts = []
            for b in blocks:
                btype = b.get("block_type", "PARAGRAPH")
                text = b.get("content_payload", {}).get("text", "")
                if btype == "HEADING":
                    html_parts.append(f"<h2 class='titulo-seccion'>{text}</h2>")
                elif btype == "IMAGE":
                    url = b.get("content_payload", {}).get("url", "")
                    alt = b.get("content_payload", {}).get("alt", "")
                    html_parts.append(f"<img src='{url}' alt='{alt}' class='evento-img' />")
                else:
                    html_parts.append(f"<p>{text}</p>")
            await websocket.send_json(
                {
                    "session_id": raw.get("session_id", "ws-live"),
                    "rendered_preview_payload": "\n".join(html_parts),
                    "sync_timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
    except WebSocketDisconnect:
        return
