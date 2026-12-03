from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.ids import uuidv7
from app.core.problems import ProblemDetailError
from app.db.models import (
    LandingCertification,
    LandingEvent,
    LandingProfile,
    LandingProject,
    LandingSkill,
)
from app.schemas.landing import (
    CertificationCreate,
    CertificationOut,
    EventCreate,
    EventOut,
    LandingFullSnapshot,
    LandingProfileOut,
    LandingProfileUpdate,
    ProjectCreate,
    ProjectOut,
    SkillCreate,
    SkillOut,
)
from app.services.cms_core_service import log_audit


def get_profile(db: Session) -> LandingProfileOut:
    p = db.get(LandingProfile, 1)
    if not p:
        raise ProblemDetailError(status=404, title="Perfil no inicializado", detail="No existe configuracion de Landing.")
    return LandingProfileOut(
        id=p.id,
        logo_primary=p.logo_primary,
        logo_accent=p.logo_accent,
        hero_greeting=p.hero_greeting,
        hero_name=p.hero_name,
        hero_title=p.hero_title,
        hero_description=p.hero_description,
        cta_text=p.cta_text,
        cta_href=p.cta_href,
        profile_image=p.profile_image,
        blog_author_name=p.blog_author_name,
        blog_author_role=p.blog_author_role,
        footer_text=p.footer_text,
        seo_title=p.seo_title,
        seo_description=p.seo_description,
        accent_color=p.accent_color,
        title_lilac_color=p.title_lilac_color,
        updated_at=p.updated_at,
    )


def update_profile(db: Session, payload: LandingProfileUpdate, actor: str) -> LandingProfileOut:
    p = db.get(LandingProfile, 1)
    if not p:
        raise ProblemDetailError(status=404, title="Perfil no encontrado", detail="No existe configuracion de Landing.")
    for field, value in payload.model_dump().items():
        setattr(p, field, value)
    p.updated_at = datetime.now(timezone.utc)
    log_audit(db, actor, "LANDING_PROFILE_UPDATED", "LandingProfile", "1", payload.hero_name)
    db.commit()
    db.refresh(p)
    return get_profile(db)


def list_skills(db: Session, only_visible: bool = False) -> list[SkillOut]:
    q = db.query(LandingSkill)
    if only_visible:
        q = q.filter(LandingSkill.is_visible.is_(True))
    rows = q.order_by(LandingSkill.order_index.asc(), LandingSkill.name.asc()).all()
    return [
        SkillOut(
            id=r.id,
            name=r.name,
            icon_url=r.icon_url,
            category=r.category,
            order_index=r.order_index,
            is_visible=r.is_visible,
        )
        for r in rows
    ]


def create_skill(db: Session, payload: SkillCreate, actor: str) -> SkillOut:
    max_ord = db.query(LandingSkill).count()
    row = LandingSkill(
        id=uuidv7(),
        name=payload.name.strip(),
        icon_url=payload.icon_url.strip(),
        category=payload.category.strip(),
        order_index=payload.order_index or (max_ord + 1),
        is_visible=payload.is_visible,
    )
    db.add(row)
    log_audit(db, actor, "SKILL_CREATED", "LandingSkill", row.id, row.name)
    db.commit()
    return SkillOut(id=row.id, name=row.name, icon_url=row.icon_url, category=row.category, order_index=row.order_index, is_visible=row.is_visible)


def update_skill(db: Session, skill_id: str, payload: SkillCreate, actor: str) -> SkillOut:
    row = db.get(LandingSkill, skill_id)
    if not row:
        raise ProblemDetailError(status=404, title="Lenguaje no encontrado", detail=f"No existe skill {skill_id}.")
    row.name = payload.name.strip()
    row.icon_url = payload.icon_url.strip()
    row.category = payload.category.strip()
    if payload.order_index is not None:
        row.order_index = payload.order_index
    row.is_visible = payload.is_visible
    log_audit(db, actor, "SKILL_UPDATED", "LandingSkill", row.id, row.name)
    db.commit()
    return SkillOut(id=row.id, name=row.name, icon_url=row.icon_url, category=row.category, order_index=row.order_index, is_visible=row.is_visible)


def delete_skill(db: Session, skill_id: str, actor: str) -> None:
    row = db.get(LandingSkill, skill_id)
    if not row:
        raise ProblemDetailError(status=404, title="Lenguaje no encontrado", detail=f"No existe skill {skill_id}.")
    db.delete(row)
    log_audit(db, actor, "SKILL_DELETED", "LandingSkill", skill_id, row.name)
    db.commit()


def list_projects(db: Session, only_visible: bool = False) -> list[ProjectOut]:
    q = db.query(LandingProject)
    if only_visible:
        q = q.filter(LandingProject.is_visible.is_(True))
    rows = q.order_by(LandingProject.order_index.asc()).all()
    return [
        ProjectOut(
            id=r.id,
            title=r.title,
            description=r.description,
            technologies=json.loads(r.technologies_json),
            repo_url=r.repo_url,
            demo_url=r.demo_url,
            order_index=r.order_index,
            is_visible=r.is_visible,
        )
        for r in rows
    ]


def create_project(db: Session, payload: ProjectCreate, actor: str) -> ProjectOut:
    max_ord = db.query(LandingProject).count()
    row = LandingProject(
        id=uuidv7(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        technologies_json=json.dumps([t.strip() for t in payload.technologies if t.strip()], ensure_ascii=False),
        repo_url=payload.repo_url,
        demo_url=payload.demo_url,
        order_index=payload.order_index or (max_ord + 1),
        is_visible=payload.is_visible,
    )
    db.add(row)
    log_audit(db, actor, "PROJECT_CREATED", "LandingProject", row.id, row.title)
    db.commit()
    return ProjectOut(
        id=row.id,
        title=row.title,
        description=row.description,
        technologies=json.loads(row.technologies_json),
        repo_url=row.repo_url,
        demo_url=row.demo_url,
        order_index=row.order_index,
        is_visible=row.is_visible,
    )


def update_project(db: Session, project_id: str, payload: ProjectCreate, actor: str) -> ProjectOut:
    row = db.get(LandingProject, project_id)
    if not row:
        raise ProblemDetailError(status=404, title="Proyecto no encontrado", detail=f"No existe proyecto {project_id}.")
    row.title = payload.title.strip()
    row.description = payload.description.strip()
    row.technologies_json = json.dumps([t.strip() for t in payload.technologies if t.strip()], ensure_ascii=False)
    row.repo_url = payload.repo_url
    row.demo_url = payload.demo_url
    if payload.order_index is not None:
        row.order_index = payload.order_index
    row.is_visible = payload.is_visible
    log_audit(db, actor, "PROJECT_UPDATED", "LandingProject", row.id, row.title)
    db.commit()
    return ProjectOut(
        id=row.id,
        title=row.title,
        description=row.description,
        technologies=json.loads(row.technologies_json),
        repo_url=row.repo_url,
        demo_url=row.demo_url,
        order_index=row.order_index,
        is_visible=row.is_visible,
    )


def delete_project(db: Session, project_id: str, actor: str) -> None:
    row = db.get(LandingProject, project_id)
    if not row:
        raise ProblemDetailError(status=404, title="Proyecto no encontrado", detail=f"No existe proyecto {project_id}.")
    db.delete(row)
    log_audit(db, actor, "PROJECT_DELETED", "LandingProject", project_id, row.title)
    db.commit()


def list_events(db: Session, only_visible: bool = False) -> list[EventOut]:
    q = db.query(LandingEvent)
    if only_visible:
        q = q.filter(LandingEvent.is_visible.is_(True))
    rows = q.order_by(LandingEvent.order_index.asc()).all()
    return [
        EventOut(
            id=r.id,
            tag=r.tag,
            title=r.title,
            description=r.description,
            image_url=r.image_url,
            event_date=r.event_date,
            order_index=r.order_index,
            is_visible=r.is_visible,
        )
        for r in rows
    ]


def create_event(db: Session, payload: EventCreate, actor: str) -> EventOut:
    max_ord = db.query(LandingEvent).count()
    row = LandingEvent(
        id=uuidv7(),
        tag=payload.tag.strip(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        image_url=payload.image_url.strip(),
        event_date=payload.event_date,
        order_index=payload.order_index or (max_ord + 1),
        is_visible=payload.is_visible,
    )
    db.add(row)
    log_audit(db, actor, "EVENT_CREATED", "LandingEvent", row.id, row.title)
    db.commit()
    return EventOut(
        id=row.id,
        tag=row.tag,
        title=row.title,
        description=row.description,
        image_url=row.image_url,
        event_date=row.event_date,
        order_index=row.order_index,
        is_visible=row.is_visible,
    )


def update_event(db: Session, event_id: str, payload: EventCreate, actor: str) -> EventOut:
    row = db.get(LandingEvent, event_id)
    if not row:
        raise ProblemDetailError(status=404, title="Evento no encontrado", detail=f"No existe evento {event_id}.")
    row.tag = payload.tag.strip()
    row.title = payload.title.strip()
    row.description = payload.description.strip()
    row.image_url = payload.image_url.strip()
    row.event_date = payload.event_date
    if payload.order_index is not None:
        row.order_index = payload.order_index
    row.is_visible = payload.is_visible
    log_audit(db, actor, "EVENT_UPDATED", "LandingEvent", row.id, row.title)
    db.commit()
    return EventOut(
        id=row.id,
        tag=row.tag,
        title=row.title,
        description=row.description,
        image_url=row.image_url,
        event_date=row.event_date,
        order_index=row.order_index,
        is_visible=row.is_visible,
    )


def delete_event(db: Session, event_id: str, actor: str) -> None:
    row = db.get(LandingEvent, event_id)
    if not row:
        raise ProblemDetailError(status=404, title="Evento no encontrado", detail=f"No existe evento {event_id}.")
    db.delete(row)
    log_audit(db, actor, "EVENT_DELETED", "LandingEvent", event_id, row.title)
    db.commit()


def list_certifications(db: Session, only_visible: bool = False) -> list[CertificationOut]:
    q = db.query(LandingCertification)
    if only_visible:
        q = q.filter(LandingCertification.is_visible.is_(True))
    rows = q.order_by(LandingCertification.order_index.asc()).all()
    return [
        CertificationOut(
            id=r.id,
            title=r.title,
            issuer=r.issuer,
            year=r.year,
            credential_url=r.credential_url,
            order_index=r.order_index,
            is_visible=r.is_visible,
        )
        for r in rows
    ]


def create_certification(db: Session, payload: CertificationCreate, actor: str) -> CertificationOut:
    max_ord = db.query(LandingCertification).count()
    row = LandingCertification(
        id=uuidv7(),
        title=payload.title.strip(),
        issuer=payload.issuer.strip(),
        year=payload.year.strip(),
        credential_url=payload.credential_url,
        order_index=payload.order_index or (max_ord + 1),
        is_visible=payload.is_visible,
    )
    db.add(row)
    log_audit(db, actor, "CERT_CREATED", "LandingCertification", row.id, row.title)
    db.commit()
    return CertificationOut(
        id=row.id,
        title=row.title,
        issuer=row.issuer,
        year=row.year,
        credential_url=row.credential_url,
        order_index=row.order_index,
        is_visible=row.is_visible,
    )


def update_certification(db: Session, cert_id: str, payload: CertificationCreate, actor: str) -> CertificationOut:
    row = db.get(LandingCertification, cert_id)
    if not row:
        raise ProblemDetailError(status=404, title="Certificacion no encontrada", detail=f"No existe certificacion {cert_id}.")
    row.title = payload.title.strip()
    row.issuer = payload.issuer.strip()
    row.year = payload.year.strip()
    row.credential_url = payload.credential_url
    if payload.order_index is not None:
        row.order_index = payload.order_index
    row.is_visible = payload.is_visible
    log_audit(db, actor, "CERT_UPDATED", "LandingCertification", row.id, row.title)
    db.commit()
    return CertificationOut(
        id=row.id,
        title=row.title,
        issuer=row.issuer,
        year=row.year,
        credential_url=row.credential_url,
        order_index=row.order_index,
        is_visible=row.is_visible,
    )


def delete_certification(db: Session, cert_id: str, actor: str) -> None:
    row = db.get(LandingCertification, cert_id)
    if not row:
        raise ProblemDetailError(status=404, title="Certificacion no encontrada", detail=f"No existe certificacion {cert_id}.")
    db.delete(row)
    log_audit(db, actor, "CERT_DELETED", "LandingCertification", cert_id, row.title)
    db.commit()


def get_landing_snapshot(db: Session, only_visible: bool = False) -> LandingFullSnapshot:
    return LandingFullSnapshot(
        profile=get_profile(db),
        skills=list_skills(db, only_visible=only_visible),
        projects=list_projects(db, only_visible=only_visible),
        events=list_events(db, only_visible=only_visible),
        certifications=list_certifications(db, only_visible=only_visible),
    )
