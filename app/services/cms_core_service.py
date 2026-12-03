from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.ids import slugify, uuidv7
from app.core.problems import ProblemDetailError
from app.db.models import AuditLog, Document, Template
from app.schemas.document import (
    CanvasBlockOut,
    DocumentCreate,
    DocumentOut,
    DocumentUpdate,
    ReviewFinding,
    ReviewReportIn,
    ReviewReportOut,
)
from app.schemas.template import MetadataFieldRule, TemplateCreate, TemplateOut, TemplateUpdate


def log_audit(db: Session, actor: str, action: str, entity_type: str, entity_id: str, detail: str = "") -> None:
    db.add(
        AuditLog(
            id=uuidv7(),
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            detail=detail,
        )
    )


def template_to_out(t: Template) -> TemplateOut:
    return TemplateOut(
        template_id=t.template_id,
        name=t.name,
        target_type=t.target_type,  # type: ignore[arg-type]
        is_default=t.is_default,
        allow_published_edit=t.allow_published_edit,
        metadata_contract=[MetadataFieldRule(**r) for r in json.loads(t.metadata_contract_json)],
        layout_structure=json.loads(t.layout_structure_json),
        created_at=t.created_at,
    )


def document_to_out(doc: Document) -> DocumentOut:
    blocks = [CanvasBlockOut(**b) for b in json.loads(doc.canvas_blocks_json)]
    frozen = json.loads(doc.frozen_template_json) if doc.frozen_template_json else None
    review_raw = json.loads(doc.latest_review_json) if doc.latest_review_json else None
    review = ReviewReportOut(**review_raw) if review_raw else None
    return DocumentOut(
        document_id=doc.document_id,
        slug=doc.slug,
        title=doc.title,
        content_type=doc.content_type,  # type: ignore[arg-type]
        status=doc.status,  # type: ignore[arg-type]
        template_id=doc.template_id,
        frozen_template=frozen,
        metadata_values=json.loads(doc.metadata_values_json),
        canvas_blocks=blocks,
        latest_review=review,
        version=doc.version,
        updated_at=doc.updated_at,
        published_at=doc.published_at,
    )


def create_template(db: Session, payload: TemplateCreate, actor: str) -> TemplateOut:
    if db.query(Template).filter(Template.name == payload.name.strip()).first():
        raise ProblemDetailError(
            status=409,
            title="Plantilla duplicada",
            detail=f"Ya existe una plantilla registrada con el nombre '{payload.name}'.",
            error_type="https://harumi.dev/problems/template-duplicate",
        )
    if not payload.metadata_contract:
        raise ProblemDetailError(
            status=422,
            title="Contrato de metadatos vacio",
            detail="Toda plantilla debe definir al menos un campo en metadata_contract.",
            error_type="https://harumi.dev/problems/empty-metadata-contract",
        )
    if payload.is_default:
        db.query(Template).update({Template.is_default: False})
    tpl = Template(
        template_id=uuidv7(),
        name=payload.name.strip(),
        target_type=payload.target_type,
        is_default=payload.is_default or db.query(Template).count() == 0,
        allow_published_edit=payload.allow_published_edit,
        metadata_contract_json=json.dumps([r.model_dump() for r in payload.metadata_contract], ensure_ascii=False),
        layout_structure_json=json.dumps(payload.layout_structure, ensure_ascii=False),
    )
    db.add(tpl)
    log_audit(db, actor, "TEMPLATE_CREATED", "Template", tpl.template_id, tpl.name)
    db.commit()
    db.refresh(tpl)
    return template_to_out(tpl)


def update_template(db: Session, template_id: str, payload: TemplateUpdate, actor: str) -> TemplateOut:
    tpl = db.get(Template, template_id)
    if not tpl:
        raise ProblemDetailError(status=404, title="Plantilla no encontrada", detail=f"No existe la plantilla {template_id}.")
    # Inmutable @ attributes check
    if payload.target_type is not None and payload.target_type != tpl.target_type:
        raise ProblemDetailError(
            status=409,
            title="Atributo inmutable",
            detail="target_type es inmutable tras crearse la plantilla (regla @).",
        )
    if payload.allow_published_edit is not None and payload.allow_published_edit != tpl.allow_published_edit:
        raise ProblemDetailError(
            status=409,
            title="Atributo inmutable",
            detail="allow_published_edit es inmutable tras crearse la plantilla (regla @).",
        )
    if tpl.is_default and not payload.is_default:
        other_default = db.query(Template).filter(Template.template_id != template_id, Template.is_default.is_(True)).first()
        if not other_default:
            raise ProblemDetailError(
                status=422,
                title="Plantilla por defecto requerida",
                detail="Debe existir exactamente una plantilla activa con is_default=true.",
            )
    if payload.is_default and not tpl.is_default:
        db.query(Template).filter(Template.template_id != template_id).update({Template.is_default: False})

    tpl.name = payload.name.strip()
    tpl.is_default = payload.is_default
    tpl.metadata_contract_json = json.dumps([r.model_dump() for r in payload.metadata_contract], ensure_ascii=False)
    tpl.layout_structure_json = json.dumps(payload.layout_structure, ensure_ascii=False)
    log_audit(db, actor, "TEMPLATE_UPDATED", "Template", tpl.template_id, tpl.name)
    db.commit()
    db.refresh(tpl)
    return template_to_out(tpl)


def delete_template(db: Session, template_id: str, fallback_template_id: str | None, actor: str) -> dict[str, Any]:
    tpl = db.get(Template, template_id)
    if not tpl:
        raise ProblemDetailError(status=404, title="Plantilla no encontrada", detail=f"No existe la plantilla {template_id}.")
    total = db.query(Template).count()
    if total <= 1:
        raise ProblemDetailError(
            status=409,
            title="Invariante de existencia minima",
            detail="No se puede eliminar la unica plantilla existente en el sistema.",
        )
    fallback: Template | None = None
    if fallback_template_id:
        fallback = db.get(Template, fallback_template_id)
        if not fallback or fallback.template_id == template_id:
            raise ProblemDetailError(
                status=422,
                title="Plantilla de respaldo invalida",
                detail="fallback_template_id no existe o coincide con la plantilla a eliminar.",
            )
    else:
        fallback = (
            db.query(Template)
            .filter(Template.template_id != template_id)
            .order_by(Template.created_at.desc())
            .first()
        )
    assert fallback is not None

    # Reasignar borradores y en revision
    drafts = (
        db.query(Document)
        .filter(Document.template_id == template_id, Document.status.in_(["BORRADOR", "EN_REVISION"]))
        .all()
    )
    for d in drafts:
        d.template_id = fallback.template_id
    # Reasignar referencias de documentos historicos si apuntaban a la eliminada (ya tienen frozen_template)
    others = db.query(Document).filter(Document.template_id == template_id).all()
    for d in others:
        d.template_id = fallback.template_id

    if tpl.is_default:
        fallback.is_default = True

    db.delete(tpl)
    log_audit(db, actor, "TEMPLATE_DELETED", "Template", template_id, f"Reasignados {len(drafts)} borradores a {fallback.template_id}")
    db.commit()
    return {
        "deleted_template_id": template_id,
        "reassigned_drafts_count": len(drafts),
        "active_fallback_template_id": fallback.template_id,
    }


def _validate_metadata_contract(contract: list[dict[str, Any]], values: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for rule in contract:
        if rule.get("is_required"):
            key = rule["field_key"]
            val = values.get(key)
            if val is None or (isinstance(val, str) and not val.strip()):
                missing.append(key)
    return missing


def create_document(db: Session, payload: DocumentCreate, actor: str) -> DocumentOut:
    tpl = db.get(Template, payload.template_id)
    if not tpl:
        raise ProblemDetailError(status=422, title="Plantilla inexistente", detail=f"template_id '{payload.template_id}' no existe.")
    if tpl.target_type != payload.content_type:
        raise ProblemDetailError(
            status=422,
            title="Tipo incompatible con plantilla",
            detail=f"La plantilla es para '{tpl.target_type}' pero el documento indica '{payload.content_type}'.",
        )
    slug = slugify(payload.slug or payload.title)
    if db.query(Document).filter(Document.slug == slug).first():
        raise ProblemDetailError(status=409, title="Slug duplicado", detail=f"El slug '{slug}' ya se encuentra registrado.")

    blocks = [
        {
            "block_id": b.block_id or uuidv7(),
            "block_type": b.block_type,
            "order_index": b.order_index,
            "content_payload": b.content_payload,
            "style_config": b.style_config,
        }
        for b in payload.canvas_blocks
    ]
    doc = Document(
        document_id=uuidv7(),
        slug=slug,
        title=payload.title.strip(),
        content_type=payload.content_type,
        status="BORRADOR",
        template_id=tpl.template_id,
        metadata_values_json=json.dumps(payload.metadata_values, ensure_ascii=False),
        canvas_blocks_json=json.dumps(blocks, ensure_ascii=False),
    )
    db.add(doc)
    log_audit(db, actor, "DOCUMENT_CREATED", "Document", doc.document_id, f"{doc.content_type}:{doc.slug}")
    db.commit()
    db.refresh(doc)
    return document_to_out(doc)


def update_document(db: Session, document_id: str, payload: DocumentUpdate, actor: str) -> tuple[DocumentOut, bool]:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status == "ARCHIVADO":
        raise ProblemDetailError(status=409, title="Documento archivado", detail="Un documento ARCHIVADO es terminal e inmutable.")

    recompilation_triggered = False
    if doc.status == "PUBLICADO":
        frozen = json.loads(doc.frozen_template_json or "{}")
        if not frozen.get("allow_published_edit", False):
            raise ProblemDetailError(
                status=409,
                title="Edicion post-publicacion bloqueada",
                detail="La plantilla congelada define allow_published_edit=false para este documento publicado.",
            )
        missing = _validate_metadata_contract(frozen.get("metadata_contract", []), payload.metadata_values)
        if missing:
            raise ProblemDetailError(
                status=422,
                title="Contrato de metadatos incompleto",
                detail=f"Faltan metadatos obligatorios de frozen_template: {', '.join(missing)}.",
            )
        recompilation_triggered = True
    elif doc.status == "EN_REVISION":
        # Regla: al editar durante EN_REVISION, retorna a BORRADOR
        doc.status = "BORRADOR"

    new_slug = slugify(payload.slug)
    conflict = db.query(Document).filter(Document.slug == new_slug, Document.document_id != document_id).first()
    if conflict:
        raise ProblemDetailError(status=409, title="Slug duplicado", detail=f"El slug '{new_slug}' pertenece a otro documento.")

    if payload.template_id and doc.status != "PUBLICADO":
        tpl = db.get(Template, payload.template_id)
        if not tpl or tpl.target_type != doc.content_type:
            raise ProblemDetailError(status=422, title="Plantilla invalida", detail="La plantilla destino no existe o no coincide con content_type.")
        doc.template_id = tpl.template_id

    blocks = [
        {
            "block_id": b.block_id or uuidv7(),
            "block_type": b.block_type,
            "order_index": b.order_index,
            "content_payload": b.content_payload,
            "style_config": b.style_config,
        }
        for b in payload.canvas_blocks
    ]
    doc.title = payload.title.strip()
    doc.slug = new_slug
    doc.metadata_values_json = json.dumps(payload.metadata_values, ensure_ascii=False)
    doc.canvas_blocks_json = json.dumps(blocks, ensure_ascii=False)
    doc.version += 1
    doc.updated_at = datetime.now(timezone.utc)
    log_audit(db, actor, "DOCUMENT_UPDATED", "Document", doc.document_id, f"v{doc.version} status={doc.status}")
    db.commit()
    db.refresh(doc)
    return document_to_out(doc), recompilation_triggered


def run_editorial_audit(title: str, blocks: list[dict[str, Any]], metadata: dict[str, Any], contract: list[dict[str, Any]]) -> ReviewReportOut:
    """Auditor editorial automatico que genera hallazgos accionables reales."""
    findings: list[ReviewFinding] = []
    if len(title.strip()) < 8:
        findings.append(
            ReviewFinding(
                severity="warning",
                field="title",
                issue="El título es muy corto para SEO y legibilidad.",
                suggestion="Usa un título descriptivo de entre 15 y 65 caracteres.",
            )
        )
    text_total = " ".join(str(b.get("content_payload", {}).get("text", "")) for b in blocks).strip()
    if len(text_total) < 40:
        findings.append(
            ReviewFinding(
                severity="warning",
                field="canvas_blocks",
                issue="Contenido textual breve detectado.",
                suggestion="Agrega más contexto o ejemplos técnicos para enriquecer la lectura.",
            )
        )
    for b in blocks:
        if b.get("block_type") == "IMAGE":
            alt = str(b.get("content_payload", {}).get("alt", "")).strip()
            if not alt:
                findings.append(
                    ReviewFinding(
                        severity="error",
                        field=f"block:{b.get('block_id')}",
                        issue="Imagen sin texto alternativo (alt).",
                        suggestion="Incluye un texto descriptivo en 'alt' para accesibilidad WCAG.",
                    )
                )
    missing = _validate_metadata_contract(contract, metadata)
    for key in missing:
        findings.append(
            ReviewFinding(
                severity="error",
                field=f"metadata.{key}",
                issue=f"Metadato obligatorio '{key}' vacío.",
                suggestion=f"Completa el campo '{key}' antes de publicar.",
            )
        )
    score = max(40, 100 - len(findings) * 15)
    return ReviewReportOut(
        report_id=uuidv7(),
        findings=findings,
        score=score,
        audited_at=datetime.now(timezone.utc),
    )


def submit_document_review(db: Session, document_id: str, actor: str) -> DocumentOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status != "BORRADOR":
        raise ProblemDetailError(status=409, title="Estado invalido", detail="Solo documentos en BORRADOR pueden enviarse a revisión.")
    blocks = json.loads(doc.canvas_blocks_json)
    if not blocks:
        raise ProblemDetailError(status=422, title="Lienzo vacio", detail="El documento debe tener al menos un bloque antes de enviarse a revisión.")

    tpl = db.get(Template, doc.template_id)
    contract = json.loads(tpl.metadata_contract_json) if tpl else []
    report = run_editorial_audit(doc.title, blocks, json.loads(doc.metadata_values_json), contract)
    doc.status = "EN_REVISION"
    doc.latest_review_json = report.model_dump_json()
    doc.updated_at = datetime.now(timezone.utc)
    log_audit(db, actor, "DOCUMENT_SUBMITTED_REVIEW", "Document", doc.document_id, f"findings={len(report.findings)}")
    db.commit()
    db.refresh(doc)
    return document_to_out(doc)


def receive_review_report(db: Session, document_id: str, payload: ReviewReportIn, actor: str) -> DocumentOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status != "EN_REVISION":
        raise ProblemDetailError(status=409, title="Estado invalido", detail="Solo se pueden adjuntar dictámenes cuando el documento está EN_REVISION.")
    report = ReviewReportOut(
        report_id=payload.report_id or uuidv7(),
        findings=payload.findings,
        score=max(40, 100 - len(payload.findings) * 15),
        audited_at=payload.audited_at or datetime.now(timezone.utc),
    )
    doc.latest_review_json = report.model_dump_json()
    doc.updated_at = datetime.now(timezone.utc)
    log_audit(db, actor, "REVIEW_REPORT_RECEIVED", "Document", doc.document_id, report.report_id)
    db.commit()
    db.refresh(doc)
    return document_to_out(doc)


def publish_document(db: Session, document_id: str, override_review_warnings: bool, actor: str) -> DocumentOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status not in ("BORRADOR", "EN_REVISION"):
        raise ProblemDetailError(status=409, title="Transicion no permitida", detail=f"No se puede publicar desde estado {doc.status}.")

    tpl = db.get(Template, doc.template_id)
    if not tpl:
        raise ProblemDetailError(status=422, title="Plantilla faltante", detail="La plantilla asociada no existe.")
    contract = json.loads(tpl.metadata_contract_json)
    metadata = json.loads(doc.metadata_values_json)
    missing = _validate_metadata_contract(contract, metadata)
    if missing:
        raise ProblemDetailError(
            status=422,
            title="Contrato de metadatos incompleto",
            detail=f"Completa los campos obligatorios antes de publicar: {', '.join(missing)}.",
        )
    if doc.latest_review_json and not override_review_warnings:
        review = json.loads(doc.latest_review_json)
        if review.get("findings"):
            raise ProblemDetailError(
                status=409,
                title="Observaciones pendientes en revision",
                detail="Existen hallazgos en latest_review. Confirma con override_review_warnings=true para publicar.",
            )

    frozen = {
        "template_id": tpl.template_id,
        "name": tpl.name,
        "target_type": tpl.target_type,
        "allow_published_edit": tpl.allow_published_edit,
        "metadata_contract": contract,
        "layout_structure": json.loads(tpl.layout_structure_json),
    }
    now = datetime.now(timezone.utc)
    doc.status = "PUBLICADO"
    doc.frozen_template_json = json.dumps(frozen, ensure_ascii=False)
    doc.published_at = now
    doc.updated_at = now
    log_audit(db, actor, "DOCUMENT_PUBLISHED", "Document", doc.document_id, doc.slug)
    db.commit()
    db.refresh(doc)
    return document_to_out(doc)


def archive_document(db: Session, document_id: str, actor: str) -> DocumentOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status != "PUBLICADO":
        raise ProblemDetailError(
            status=409,
            title="Solo publicaciones pueden archivarse",
            detail="Los borradores se eliminan fisicamente con DELETE; el archivado aplica unicamente a documentos PUBLICADOS.",
        )
    doc.status = "ARCHIVADO"
    doc.updated_at = datetime.now(timezone.utc)
    log_audit(db, actor, "DOCUMENT_ARCHIVED", "Document", doc.document_id, doc.slug)
    db.commit()
    db.refresh(doc)
    return document_to_out(doc)


def delete_document(db: Session, document_id: str, actor: str) -> None:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status in ("PUBLICADO", "ARCHIVADO"):
        raise ProblemDetailError(
            status=409,
            title="Eliminacion fisica prohibida",
            detail="Ningun documento PUBLICADO o ARCHIVADO puede eliminarse fisicamente (Invariante 3).",
        )
    db.delete(doc)
    log_audit(db, actor, "DOCUMENT_DELETED", "Document", document_id, doc.slug)
    db.commit()
