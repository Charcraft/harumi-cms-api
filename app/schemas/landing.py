from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class LandingProfileUpdate(BaseModel):
    logo_primary: str = Field(..., min_length=1, max_length=60)
    logo_accent: str = Field(default=".Dev", max_length=60)
    hero_greeting: str = Field(..., min_length=1, max_length=120)
    hero_name: str = Field(..., min_length=2, max_length=160)
    hero_title: str = Field(..., min_length=4, max_length=240)
    hero_description: str = Field(..., min_length=4, max_length=1000)
    cta_text: str = Field(..., min_length=2, max_length=80)
    cta_href: str = Field(default="#proyectos", max_length=180)
    profile_image: str = Field(..., min_length=1, max_length=500)
    blog_author_name: str = Field(..., min_length=2, max_length=140)
    blog_author_role: str = Field(..., min_length=2, max_length=180)
    footer_text: str = Field(..., min_length=2, max_length=300)
    seo_title: str = Field(..., min_length=4, max_length=200)
    seo_description: str = Field(..., min_length=4, max_length=500)
    accent_color: str = Field(default="#FFB6C1", pattern=r"^#[0-9a-fA-F]{6}$")
    title_lilac_color: str = Field(default="#9D8BB0", pattern=r"^#[0-9a-fA-F]{6}$")


class LandingProfileOut(LandingProfileUpdate):
    id: int
    updated_at: datetime


class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    icon_url: str = Field(..., min_length=4, max_length=500)
    category: str = Field(default="Lenguaje", max_length=60)
    order_index: int | None = None
    is_visible: bool = True


class SkillOut(BaseModel):
    id: str
    name: str
    icon_url: str
    category: str
    order_index: int
    is_visible: bool


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    description: str = Field(..., min_length=5, max_length=1200)
    technologies: list[str] = Field(default_factory=list)
    repo_url: str | None = None
    demo_url: str | None = None
    order_index: int | None = None
    is_visible: bool = True


class ProjectOut(BaseModel):
    id: str
    title: str
    description: str
    technologies: list[str]
    repo_url: str | None = None
    demo_url: str | None = None
    order_index: int
    is_visible: bool


class EventCreate(BaseModel):
    tag: str = Field(..., min_length=2, max_length=100)
    title: str = Field(..., min_length=3, max_length=220)
    description: str = Field(..., min_length=5, max_length=2000)
    image_url: str = Field(..., min_length=2, max_length=500)
    event_date: str | None = None
    order_index: int | None = None
    is_visible: bool = True


class EventOut(BaseModel):
    id: str
    tag: str
    title: str
    description: str
    image_url: str
    event_date: str | None = None
    order_index: int
    is_visible: bool


class CertificationCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    issuer: str = Field(..., min_length=2, max_length=160)
    year: str = Field(..., min_length=2, max_length=20)
    credential_url: str | None = None
    order_index: int | None = None
    is_visible: bool = True


class CertificationOut(BaseModel):
    id: str
    title: str
    issuer: str
    year: str
    credential_url: str | None = None
    order_index: int
    is_visible: bool


class LandingFullSnapshot(BaseModel):
    profile: LandingProfileOut
    skills: list[SkillOut]
    projects: list[ProjectOut]
    events: list[EventOut]
    certifications: list[CertificationOut]
