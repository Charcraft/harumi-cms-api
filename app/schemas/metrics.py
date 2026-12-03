from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class MetricEventCreate(BaseModel):
    site_slug: Literal["landing", "blog"]
    document_id: str | None = None
    path: str = Field(..., min_length=1, max_length=260)
    event_type: Literal["pageview", "click", "read"] = "pageview"
    visitor_hash: str | None = None
    dwell_seconds: int = Field(default=60, ge=0, le=3600)
    bounced: bool = False
    converted: bool = False
    referrer: str = Field(default="directo", max_length=120)


class DailyPoint(BaseModel):
    date: str
    landing_views: int
    blog_views: int
    total_views: int


class SiteMetricSummary(BaseModel):
    site_slug: str
    site_name: str
    views_total: int
    unique_visitors: int
    avg_dwell_time_sec: int
    bounce_rate_pct: float
    conversion_rate_pct: float
    share_pct: float


class TopContentItem(BaseModel):
    id: str
    title: str
    site_slug: str
    category: str
    views: int
    featured: bool
    status: str


class ContentHealthItem(BaseModel):
    code: str
    label: str
    status: Literal["ok", "warning"]
    detail: str


class MetricsDashboardSummary(BaseModel):
    period_days: int
    total_views: int
    unique_visitors: int
    avg_dwell_time_sec: int
    bounce_rate_pct: float
    published_posts: int
    draft_posts: int
    pending_comments: int
    landing_items_count: int
    sites: list[SiteMetricSummary]
    daily_series: list[DailyPoint]
    top_content: list[TopContentItem]
    top_referrers: list[dict[str, int | str]]
    content_health: list[ContentHealthItem]


class DocumentMetricsOut(BaseModel):
    document_id: str
    metric_reference_id: str
    views_total: int
    unique_visitors: int
    avg_dwell_time_sec: int
    bounce_rate_bp: int
    conversion_rate_bp: int
    ad_impressions: int
    post_lifecycle_stage: Literal["LANZAMIENTO", "CRECIMIENTO", "MADUREZ", "EVERGREEN"]
