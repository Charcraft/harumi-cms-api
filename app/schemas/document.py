from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ContentType = Literal["LANDING_CV", "DEV_BLOG"]
DocumentStatus = Literal["BORRADOR", "EN_REVISION", "PUBLICADO", "ARCHIVADO"]


class CanvasBlockIn(BaseModel):
    block_id: str | None = None
    block_type: str = Field(..., min_length=2, max_length=40)
    order_index: int = Field(..., ge=1)
    content_payload: dict[str, Any] = Field(default_factory=dict)
    style_config: dict[str, Any] | None = None


class CanvasBlockOut(BaseModel):
    block_id: str
    block_type: str
    order_index: int
    content_payload: dict[str, Any]
    style_config: dict[str, Any] | None = None


class ReviewFinding(BaseModel):
    severity: Literal["info", "warning", "error"] = "warning"
    field: str
    issue: str
    suggestion: str


class ReviewReportIn(BaseModel):
    report_id: str | None = None
    findings: list[ReviewFinding] = Field(default_factory=list)
    audited_at: datetime | None = None


class ReviewReportOut(BaseModel):
    report_id: str
    findings: list[ReviewFinding]
    score: int = 100
    audited_at: datetime


class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    slug: str | None = Field(default=None, max_length=180)
    content_type: ContentType
    template_id: str
    metadata_values: dict[str, Any] = Field(default_factory=dict)
    canvas_blocks: list[CanvasBlockIn] = Field(default_factory=list)


class DocumentUpdate(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    slug: str = Field(..., min_length=2, max_length=180)
    template_id: str | None = None
    metadata_values: dict[str, Any] = Field(default_factory=dict)
    canvas_blocks: list[CanvasBlockIn] = Field(default_factory=list)


class DocumentPublishRequest(BaseModel):
    override_review_warnings: bool = True


class DocumentOut(BaseModel):
    document_id: str
    slug: str
    title: str
    content_type: ContentType
    status: DocumentStatus
    template_id: str
    frozen_template: dict[str, Any] | None = None
    metadata_values: dict[str, Any]
    canvas_blocks: list[CanvasBlockOut]
    latest_review: ReviewReportOut | None = None
    version: int
    updated_at: datetime
    published_at: datetime | None = None


class DocumentListResponse(BaseModel):
    items: list[DocumentOut]
    total: int
    next_cursor: str | None = None
