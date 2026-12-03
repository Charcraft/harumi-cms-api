from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

TargetType = Literal["LANDING_CV", "DEV_BLOG"]
FieldExpectedType = Literal["STRING", "INT", "BOOL", "URL", "LIST"]


class MetadataFieldRule(BaseModel):
    field_key: str = Field(..., min_length=1, max_length=60)
    expected_type: FieldExpectedType = "STRING"
    is_required: bool = False


class TemplateCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=140)
    target_type: TargetType
    is_default: bool = False
    allow_published_edit: bool = True
    metadata_contract: list[MetadataFieldRule] = Field(..., min_length=1)
    layout_structure: dict[str, Any] = Field(default_factory=dict)


class TemplateUpdate(BaseModel):
    name: str = Field(..., min_length=3, max_length=140)
    target_type: TargetType | None = None
    allow_published_edit: bool | None = None
    is_default: bool
    metadata_contract: list[MetadataFieldRule] = Field(..., min_length=1)
    layout_structure: dict[str, Any] = Field(default_factory=dict)


class TemplateOut(BaseModel):
    template_id: str
    name: str
    target_type: TargetType
    is_default: bool
    allow_published_edit: bool
    metadata_contract: list[MetadataFieldRule]
    layout_structure: dict[str, Any]
    created_at: datetime


class TemplateListResponse(BaseModel):
    items: list[TemplateOut]
    next_cursor: str | None = None


class TemplateDeleteRequest(BaseModel):
    fallback_template_id: str | None = None


class TemplateDeleteResponse(BaseModel):
    deleted_template_id: str
    reassigned_drafts_count: int
    active_fallback_template_id: str
