from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.database import get_db
from app.db.models import User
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
from app.services import landing_service

router = APIRouter(prefix="/api/v1/landing", tags=["Sitio 1 — Landing Profesional (Harumi.Dev)"])


@router.get("", response_model=LandingFullSnapshot, summary="Obtener snapshot completo editable de la Landing")
def get_landing_all(db: Session = Depends(get_db)) -> LandingFullSnapshot:
    return landing_service.get_landing_snapshot(db, only_visible=False)


@router.get("/profile", response_model=LandingProfileOut, summary="Obtener Hero, Navegacion, SEO y Footer")
def get_profile(db: Session = Depends(get_db)) -> LandingProfileOut:
    return landing_service.get_profile(db)


@router.put("/profile", response_model=LandingProfileOut, summary="Actualizar Hero, Navegacion, SEO, Tema y Footer")
def update_profile(
    payload: LandingProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> LandingProfileOut:
    return landing_service.update_profile(db, payload, actor=user.email)


# --- Skills / Lenguajes ---
@router.get("/skills", response_model=list[SkillOut], summary="Listar lenguajes y tecnologias")
def list_skills(db: Session = Depends(get_db)) -> list[SkillOut]:
    return landing_service.list_skills(db)


@router.post("/skills", response_model=SkillOut, status_code=201, summary="Agregar lenguaje o tecnologia")
def create_skill(payload: SkillCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> SkillOut:
    return landing_service.create_skill(db, payload, actor=user.email)


@router.put("/skills/{skill_id}", response_model=SkillOut, summary="Editar lenguaje o tecnologia")
def update_skill(skill_id: str, payload: SkillCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> SkillOut:
    return landing_service.update_skill(db, skill_id, payload, actor=user.email)


@router.delete("/skills/{skill_id}", status_code=204, summary="Eliminar lenguaje")
def delete_skill(skill_id: str, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> Response:
    landing_service.delete_skill(db, skill_id, actor=user.email)
    return Response(status_code=204)


# --- Projects / Proyectos ---
@router.get("/projects", response_model=list[ProjectOut], summary="Listar proyectos del portafolio")
def list_projects(db: Session = Depends(get_db)) -> list[ProjectOut]:
    return landing_service.list_projects(db)


@router.post("/projects", response_model=ProjectOut, status_code=201, summary="Agregar proyecto al portafolio")
def create_project(payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> ProjectOut:
    return landing_service.create_project(db, payload, actor=user.email)


@router.put("/projects/{project_id}", response_model=ProjectOut, summary="Editar proyecto del portafolio")
def update_project(project_id: str, payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> ProjectOut:
    return landing_service.update_project(db, project_id, payload, actor=user.email)


@router.delete("/projects/{project_id}", status_code=204, summary="Eliminar proyecto")
def delete_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> Response:
    landing_service.delete_project(db, project_id, actor=user.email)
    return Response(status_code=204)


# --- Events / Eventos ---
@router.get("/events", response_model=list[EventOut], summary="Listar eventos y torneos")
def list_events(db: Session = Depends(get_db)) -> list[EventOut]:
    return landing_service.list_events(db)


@router.post("/events", response_model=EventOut, status_code=201, summary="Agregar evento o logro")
def create_event(payload: EventCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> EventOut:
    return landing_service.create_event(db, payload, actor=user.email)


@router.put("/events/{event_id}", response_model=EventOut, summary="Editar evento")
def update_event(event_id: str, payload: EventCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> EventOut:
    return landing_service.update_event(db, event_id, payload, actor=user.email)


@router.delete("/events/{event_id}", status_code=204, summary="Eliminar evento")
def delete_event(event_id: str, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> Response:
    landing_service.delete_event(db, event_id, actor=user.email)
    return Response(status_code=204)


# --- Certifications / Certificaciones ---
@router.get("/certifications", response_model=list[CertificationOut], summary="Listar certificaciones y cursos")
def list_certifications(db: Session = Depends(get_db)) -> list[CertificationOut]:
    return landing_service.list_certifications(db)


@router.post("/certifications", response_model=CertificationOut, status_code=201, summary="Agregar certificacion o curso")
def create_certification(payload: CertificationCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> CertificationOut:
    return landing_service.create_certification(db, payload, actor=user.email)


@router.put("/certifications/{cert_id}", response_model=CertificationOut, summary="Editar certificacion")
def update_certification(cert_id: str, payload: CertificationCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> CertificationOut:
    return landing_service.update_certification(db, cert_id, payload, actor=user.email)


@router.delete("/certifications/{cert_id}", status_code=204, summary="Eliminar certificacion")
def delete_certification(cert_id: str, db: Session = Depends(get_db), user: User = Depends(require_admin)) -> Response:
    landing_service.delete_certification(db, cert_id, actor=user.email)
    return Response(status_code=204)
