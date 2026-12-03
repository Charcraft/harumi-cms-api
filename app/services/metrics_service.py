from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.ids import uuidv7
from app.core.problems import ProblemDetailError
from app.db.models import (
    BlogComment,
    BlogPost,
    Document,
    LandingCertification,
    LandingEvent,
    LandingProfile,
    LandingProject,
    LandingSkill,
    MetricEvent,
)
from app.schemas.metrics import (
    ContentHealthItem,
    DailyPoint,
    DocumentMetricsOut,
    MetricEventCreate,
    MetricsDashboardSummary,
    SiteMetricSummary,
    TopContentItem,
)


def ingest_metric_event(db: Session, payload: MetricEventCreate, client_ip: str = "anon") -> dict:
    vhash = payload.visitor_hash or hashlib.sha256(f"{client_ip}:{payload.site_slug}".encode()).hexdigest()[:16]
    ev = MetricEvent(
        id=uuidv7(),
        site_slug=payload.site_slug,
        document_id=payload.document_id,
        path=payload.path,
        event_type=payload.event_type,
        visitor_hash=vhash,
        dwell_seconds=payload.dwell_seconds,
        bounced=payload.bounced,
        converted=payload.converted,
        referrer=(payload.referrer or "directo").strip()[:120],
    )
    db.add(ev)
    if payload.document_id:
        post = db.query(BlogPost).filter(BlogPost.document_id == payload.document_id).first()
        if post:
            post.views_count += 1
    db.commit()
    return {"id": ev.id, "recorded": True, "site_slug": ev.site_slug}


def _site_stats(events: list[MetricEvent], site_slug: str, site_name: str, total_all: int) -> SiteMetricSummary:
    subset = [e for e in events if e.site_slug == site_slug]
    views = len(subset)
    uniques = len({e.visitor_hash for e in subset})
    avg_dwell = int(sum(e.dwell_seconds for e in subset) / views) if views else 0
    bounce = round((sum(1 for e in subset if e.bounced) / views) * 100, 1) if views else 0.0
    conv = round((sum(1 for e in subset if e.converted) / views) * 100, 1) if views else 0.0
    share = round((views / total_all) * 100, 1) if total_all else 0.0
    return SiteMetricSummary(
        site_slug=site_slug,
        site_name=site_name,
        views_total=views,
        unique_visitors=uniques,
        avg_dwell_time_sec=avg_dwell,
        bounce_rate_pct=bounce,
        conversion_rate_pct=conv,
        share_pct=share,
    )


def build_dashboard_summary(db: Session, days: int = 14) -> MetricsDashboardSummary:
    days = max(1, min(days, 90))
    since = datetime.now(timezone.utc) - timedelta(days=days)
    events = db.query(MetricEvent).filter(MetricEvent.created_at >= since).all()

    total_views = len(events)
    unique_visitors = len({e.visitor_hash for e in events})
    avg_dwell = int(sum(e.dwell_seconds for e in events) / total_views) if total_views else 0
    bounce_pct = round((sum(1 for e in events if e.bounced) / total_views) * 100, 1) if total_views else 0.0

    sites = [
        _site_stats(events, "landing", "Landing Profesional (Harumi.Dev)", total_views),
        _site_stats(events, "blog", "Blog Personal (Harumi.Dev)", total_views),
    ]

    # Daily time series
    bucket: dict[str, dict[str, int]] = defaultdict(lambda: {"landing": 0, "blog": 0})
    now = datetime.now(timezone.utc)
    for offset in range(days - 1, -1, -1):
        dkey = (now - timedelta(days=offset)).strftime("%Y-%m-%d")
        _ = bucket[dkey]
    for ev in events:
        dkey = ev.created_at.strftime("%Y-%m-%d")
        if dkey in bucket:
            bucket[dkey][ev.site_slug] = bucket[dkey].get(ev.site_slug, 0) + 1

    daily_series = [
        DailyPoint(
            date=d,
            landing_views=vals["landing"],
            blog_views=vals["blog"],
            total_views=vals["landing"] + vals["blog"],
        )
        for d, vals in sorted(bucket.items())
    ]

    posts = db.query(BlogPost).all()
    published_posts = sum(1 for p in posts if p.status == "PUBLICADO")
    draft_posts = sum(1 for p in posts if p.status in ("BORRADOR", "EN_REVISION"))
    pending_comments = db.query(BlogComment).filter(BlogComment.approved.is_(False)).count()
    landing_items = (
        db.query(LandingSkill).count()
        + db.query(LandingProject).count()
        + db.query(LandingEvent).count()
        + db.query(LandingCertification).count()
    )

    # Top content ranking (Landing + Blog posts)
    landing_views = sites[0].views_total
    top_items: list[TopContentItem] = [
        TopContentItem(
            id="landing-main",
            title="Portafolio y Landing Profesional (Harumi.Dev)",
            site_slug="landing",
            category="Landing",
            views=landing_views,
            featured=True,
            status="PUBLICADO",
        )
    ]
    for p in posts:
        top_items.append(
            TopContentItem(
                id=p.id,
                title=p.titulo,
                site_slug="blog",
                category=p.categoria,
                views=p.views_count,
                featured=p.destacado,
                status=p.status,
            )
        )
    top_items.sort(key=lambda x: x.views, reverse=True)

    ref_counts = Counter(e.referrer for e in events)
    top_referrers = [{"source": src, "visits": cnt} for src, cnt in ref_counts.most_common(5)]

    # Content health checks (real actionable checks!)
    profile = db.get(LandingProfile, 1)
    health: list[ContentHealthItem] = []
    if profile and len(profile.seo_description.strip()) >= 50:
        health.append(ContentHealthItem(code="seo", label="Metadatos SEO completos", status="ok", detail="Título y descripción SEO listos para buscadores."))
    else:
        health.append(ContentHealthItem(code="seo", label="Descripción SEO corta", status="warning", detail="Agrega una descripción SEO de al menos 50 caracteres en Hero y Portada."))

    featured_count = sum(1 for p in posts if p.destacado and p.status == "PUBLICADO")
    if featured_count >= 2:
        health.append(ContentHealthItem(code="carousel", label='Carrusel "Projekt" activo', status="ok", detail=f"{featured_count} publicaciones destacadas en el carrusel del blog."))
    else:
        health.append(ContentHealthItem(code="carousel", label='Pocas entradas en carrusel "Projekt"', status="warning", detail="Marca al menos 2 publicaciones como destacadas para lucir el carrusel."))

    if draft_posts == 0:
        health.append(ContentHealthItem(code="drafts", label="Flujo editorial al día", status="ok", detail="No hay borradores pendientes de publicar."))
    else:
        health.append(ContentHealthItem(code="drafts", label=f"{draft_posts} publicación(es) en borrador/revisión", status="warning", detail="Revisa y publica tus borradores cuando estén listos."))

    if profile and "osisisi" in profile.footer_text.lower():
        health.append(ContentHealthItem(code="footer", label="Texto informal en pie de página", status="warning", detail="Revisa el texto del footer en Landing → Hero y Portada."))
    else:
        health.append(ContentHealthItem(code="footer", label="Pie de página profesional", status="ok", detail="El copyright del sitio luce limpio y profesional."))

    return MetricsDashboardSummary(
        period_days=days,
        total_views=total_views,
        unique_visitors=unique_visitors,
        avg_dwell_time_sec=avg_dwell,
        bounce_rate_pct=bounce_pct,
        published_posts=published_posts,
        draft_posts=draft_posts,
        pending_comments=pending_comments,
        landing_items_count=landing_items,
        sites=sites,
        daily_series=daily_series,
        top_content=top_items[:8],
        top_referrers=top_referrers,
        content_health=health,
    )


def get_document_metrics(db: Session, document_id: str) -> DocumentMetricsOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise ProblemDetailError(status=404, title="Documento no encontrado", detail=f"No existe el documento {document_id}.")
    if doc.status in ("BORRADOR", "EN_REVISION"):
        raise ProblemDetailError(
            status=409,
            title="Documento aun no publicado",
            detail="Solo los documentos PUBLICADOS o ARCHIVADOS poseen rastreo analitico (regla CMS Core).",
        )
    events = db.query(MetricEvent).filter(MetricEvent.document_id == document_id).all()
    views = len(events)
    uniques = len({e.visitor_hash for e in events})
    avg_dwell = int(sum(e.dwell_seconds for e in events) / views) if views else 140
    bounce_bp = int((sum(1 for e in events if e.bounced) / views) * 10000) if views else 2800
    conv_bp = int((sum(1 for e in events if e.converted) / views) * 10000) if views else 450
    stage = "CRECIMIENTO" if views >= 20 else "LANZAMIENTO"
    return DocumentMetricsOut(
        document_id=document_id,
        metric_reference_id=f"met-{document_id[:13]}",
        views_total=views,
        unique_visitors=uniques,
        avg_dwell_time_sec=avg_dwell,
        bounce_rate_bp=bounce_bp,
        conversion_rate_bp=conv_bp,
        ad_impressions=views * 2,
        post_lifecycle_stage=stage,  # type: ignore[arg-type]
    )
