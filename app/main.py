from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.problems import register_problem_handlers
from app.db.database import Base, SessionLocal, engine, refresh_sqlite_from_blob, sync_sqlite_to_blob
from app.db.seed import seed_database
from app.routers import auth, blog, documents, landing, media, metrics, public, templates, tools

OPENAPI_TAGS = [
    {"name": "Autenticacion (JWT)", "description": "Inicio de sesion, renovacion de tokens y perfil del administrador."},
    {"name": "CMS Core — Plantillas", "description": "Gestion de plantillas reutilizables con contratos de metadatos e invariantes de existencia."},
    {"name": "CMS Core — Documentos y Flujo Editorial", "description": "Ciclo de vida BORRADOR -> EN_REVISION -> PUBLICADO -> ARCHIVADO, auditoria editorial, frozen_template y WebSocket live-preview."},
    {"name": "Sitio 1 — Landing Profesional (Harumi.Dev)", "description": "Gestion granular por seccion de la Landing Profesional: Hero/Portada, Lenguajes, Proyectos, Eventos y Certificaciones."},
    {"name": "Sitio 2 — Blog Personal (Harumi.Dev)", "description": "CRUD de publicaciones, carrusel Projekt de destacados, auditoria de borradores y moderacion de comentarios."},
    {"name": "Biblioteca de Medios", "description": "Galeria multimedia y subida segura con validacion MIME real y texto alternativo obligatorio."},
    {"name": "Metrics API — Analitica y Telemetria", "description": "Segunda API logica: recoleccion de visitas, retencion, fuentes de trafico y salud editorial."},
    {"name": "Entrega Publica — Sitios de Harumi", "description": "Endpoints publicos de lectura que hidratan la Landing y el Blog en vivo."},
    {"name": "Herramientas y Respaldo", "description": "Respaldo JSON completo y bitacora de auditoria."},
]


def _init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _init_db()
    settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "API REST & WebSocket del sistema **Harumi.Dev Studio CMS** para la materia de "
            "**Aplicaciones Web (UPChiapas)**. Organiza, edita, audita y mide los dos sitios de "
            "Harumi Jacqueline Rincón Acero (**Landing Profesional** y **Blog Personal**), "
            "integrando la especificación **CMS Core API** y la **Metrics API**."
        ),
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS else ["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["ETag", "X-CMS-Version"],
    )

    @app.middleware("http")
    async def persist_state_middleware(request: Request, call_next):
        if request.url.path.startswith("/api/"):
            is_write = request.method in ("POST", "PUT", "PATCH", "DELETE")
            refresh_sqlite_from_blob(force=is_write)
        response = await call_next(request)
        response.headers["X-CMS-Version"] = settings.APP_VERSION
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status_code < 400 and request.url.path.startswith("/api/"):
            sync_sqlite_to_blob()
        return response

    register_problem_handlers(app)

    # Ensure DB exists even in serverless cold starts where ASGI lifespan may be deferred
    _init_db()
    settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    # Register routers
    app.include_router(auth.router)
    app.include_router(templates.router)
    app.include_router(documents.router)
    app.include_router(landing.router)
    app.include_router(blog.router)
    app.include_router(media.router)
    app.include_router(metrics.router)
    app.include_router(public.router)
    app.include_router(tools.router)

    @app.get("/health", tags=["Herramientas y Respaldo"], summary="Estado operativo del servicio")
    def health():
        return {
            "status": "ok",
            "service": "harumi-cms-api",
            "version": settings.APP_VERSION,
            "apis": ["cms-core-api", "metrics-api", "landing-api", "blog-api"],
            "docs": "/docs",
            "redoc": "/redoc",
            "sites": {"landing": "/site/landing/", "blog": "/site/blog/"},
        }

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse(url="/docs")

    # Mount Harumi's live public websites & uploaded media
    if settings.SITES_DIR.exists():
        app.mount("/site", StaticFiles(directory=str(settings.SITES_DIR), html=True), name="sites")
    app.mount("/uploads", StaticFiles(directory=str(settings.UPLOADS_DIR)), name="uploads")

    return app


app = create_app()
