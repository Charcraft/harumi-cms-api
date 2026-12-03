# Harumi.Dev Studio — CMS Core & Metrics API (FastAPI)

Backend REST y WebSocket para la materia de **Aplicaciones Web** (Universidad Politécnica de Chiapas · Ingeniería en Tecnologías de la Información e Innovación Digital · Grupo `4.° C`).

### Enlaces en producción
- **API en vivo:** https://harumi-cms-api.vercel.app
- **Swagger UI interactivo:** https://harumi-cms-api.vercel.app/docs
- **ReDoc:** https://harumi-cms-api.vercel.app/redoc
- **Frontend CMS desplegado:** https://harumi-cms-frontend.vercel.app
- **Landing Profesional en vivo:** https://harumi-cms-api.vercel.app/site/landing/
- **Blog Personal en vivo:** https://harumi-cms-api.vercel.app/site/blog/

Administra, audita, mide y sirve en tiempo real los dos proyectos web de **Harumi Jacqueline Rincón Acero**:
1. **Landing Profesional (`Harumi.Dev`):** Portada/Hero, Lenguajes, Proyectos, Eventos y Torneos de Robótica, Certificaciones, SEO y paleta *coquette*.
2. **Blog Personal (`Harumi.Dev`):** Publicaciones con flujo editorial, carrusel de destacados *Projekt* y moderación de comentarios.

---

## Arquitectura y separación en 2 APIs lógicas

| Módulo / API | Prefijo | Responsabilidad |
|---|---|---|
| **Autenticación JWT** | `/api/v1/auth/*` | Login, rotación de refresh tokens y validación Bearer RBAC (`ADMIN` / `EDITOR`). |
| **CMS Core API** | `/api/v1/templates`, `/api/v1/documents` | Contratos de metadatos, invariantes de existencia, ciclo `BORRADOR -> EN_REVISION -> PUBLICADO -> ARCHIVADO`, `frozen_template`, auditoría automática, `Idempotency-Key`, `ETag`, errores RFC 9457 (`application/problem+json`) y WebSocket `live-preview`. |
| **Landing & Blog API** | `/api/v1/landing/*`, `/api/v1/blog/*` | Edición granular por sección para ambos sitios + compatibilidad legacy `/api/posts` y `/api/comentarios`. |
| **Biblioteca de Medios** | `/api/v1/media` | Galería precargada con las 7 fotografías originales + subida multipart con validación binaria MIME y `alt_text` obligatorio. |
| **Metrics API (2.ª API)** | `/api/v1/metrics/*` | Ingesta de eventos reales (`pageview`, `click`, `read`), resumen por sitio (`landing` vs `blog`), retención, fuentes de tráfico y salud editorial. |
| **Entrega Pública** | `/api/v1/public/*`, `/site/landing/`, `/site/blog/` | Sitios reales de Harumi hidratados desde la base de datos en tiempo real con su hoja `styles.css` original. |

---

## Instalación y ejecución local

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

- **Swagger UI interactivo:** `http://localhost:8080/docs`
- **ReDoc:** `http://localhost:8080/redoc`
- **Health Check:** `http://localhost:8080/health`
- **Landing en vivo:** `http://localhost:8080/site/landing/`
- **Blog en vivo:** `http://localhost:8080/site/blog/`

### Ejecución con Docker

```bash
docker compose up -d --build
```

### Pruebas automatizadas (`pytest`)

```bash
python -m pytest tests/test_api.py -v
```

---

## Documentación de la API (`docs/`)

- `docs/openapi.yaml` y `docs/openapi.json` — Especificación OpenAPI 3.1 exportada directamente desde FastAPI (41 rutas / 61 operaciones).
- `docs/HarumiCMS_Postman_Collection.json` — Colección Postman v2.1 lista para importar con captura automática de token JWT.
- `docs/Documentacion_API_HarumiCMS.pdf` — Documento técnico oficial listo para entrega.
- `docs/diagramas/` — Diagramas de arquitectura, máquina de estados editorial y secuencia.
