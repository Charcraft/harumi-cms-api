from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.metrics import (
    DocumentMetricsOut,
    MetricEventCreate,
    MetricsDashboardSummary,
    SiteMetricSummary,
)
from app.services import metrics_service

router = APIRouter(prefix="/api/v1/metrics", tags=["Metrics API — Analitica y Telemetria"])


@router.post("/events", status_code=201, summary="Registrar evento de navegacion o lectura (Landing / Blog)")
def ingest_event(payload: MetricEventCreate, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "anon"
    return metrics_service.ingest_metric_event(db, payload, client_ip=ip)


@router.get("/summary", response_model=MetricsDashboardSummary, summary="Resumen analitico global (Landing + Blog + salud de contenido)")
def get_summary(
    days: int = Query(default=14, ge=1, le=90),
    db: Session = Depends(get_db),
) -> MetricsDashboardSummary:
    return metrics_service.build_dashboard_summary(db, days=days)


@router.get("/sites/{site_slug}", response_model=SiteMetricSummary, summary="Metricas filtradas por sitio (landing o blog)")
def get_site_metrics(
    site_slug: str,
    days: int = Query(default=14, ge=1, le=90),
    db: Session = Depends(get_db),
) -> SiteMetricSummary:
    summary = metrics_service.build_dashboard_summary(db, days=days)
    match = next((s for s in summary.sites if s.site_slug == site_slug), None)
    return match or summary.sites[0]


@router.get("/documents/{document_id}", response_model=DocumentMetricsOut, summary="Metricas detalladas de un documento publicado")
def get_doc_metrics(document_id: str, db: Session = Depends(get_db)) -> DocumentMetricsOut:
    return metrics_service.get_document_metrics(db, document_id)
