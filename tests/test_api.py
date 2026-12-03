from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Isolate test database before importing app
_tmp = tempfile.mkdtemp(prefix="harumi_cms_test_")
os.environ["SQLITE_DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["UPLOADS_DIR"] = str(Path(_tmp) / "uploads")
os.environ.pop("BLOB_READ_WRITE_TOKEN", None)
os.environ.pop("DATABASE_URL", None)

from fastapi.testclient import TestClient  # noqa: E402
from app.main import create_app  # noqa: E402

client = TestClient(create_app())


def _auth_headers() -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"email": "harumi@harumi.dev", "password": "HarumiCMS2026!"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_public_sites():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    land = client.get("/api/v1/public/landing")
    assert land.status_code == 200
    assert len(land.json()["skills"]) == 6
    assert len(land.json()["events"]) == 6
    assert len(land.json()["certifications"]) == 3

    blog = client.get("/api/v1/public/blog")
    assert blog.status_code == 200
    assert len(blog.json()["posts"]) == 4
    assert len(blog.json()["comments"]) == 3

    html_land = client.get("/site/landing/")
    assert html_land.status_code == 200 and "Harumi" in html_land.text
    html_blog = client.get("/site/blog/")
    assert html_blog.status_code == 200 and "Projekt" in html_blog.text


def test_auth_login_and_refresh():
    bad = client.post("/api/v1/auth/login", json={"email": "harumi@harumi.dev", "password": "wrong"})
    assert bad.status_code == 401
    assert bad.headers["content-type"].startswith("application/problem+json")

    ok = client.post("/api/v1/auth/login", json={"email": "harumi@harumi.dev", "password": "HarumiCMS2026!"})
    assert ok.status_code == 200
    data = ok.json()
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert ref.status_code == 200
    assert ref.json()["user"]["email"] == "harumi@harumi.dev"


def test_cms_core_templates_and_invariants():
    headers = _auth_headers()
    r = client.get("/api/v1/templates")
    assert r.status_code == 200
    assert len(r.json()["items"]) >= 2

    # Create with Idempotency-Key
    payload = {
        "name": "Plantilla Galeria Proyectos",
        "target_type": "DEV_BLOG",
        "is_default": False,
        "allow_published_edit": False,
        "metadata_contract": [{"field_key": "categoria", "expected_type": "STRING", "is_required": True}],
        "layout_structure": {"regions": ["header", "main"]},
    }
    idem = {**headers, "Idempotency-Key": "tpl-idem-001"}
    c1 = client.post("/api/v1/templates", json=payload, headers=idem)
    c2 = client.post("/api/v1/templates", json=payload, headers=idem)
    assert c1.status_code == 201 and c2.status_code == 201
    assert c1.json()["template_id"] == c2.json()["template_id"]

    tid = c1.json()["template_id"]
    # Immutable @ target_type -> 409
    bad_mut = client.put(
        f"/api/v1/templates/{tid}",
        json={**payload, "target_type": "LANDING_CV"},
        headers=headers,
    )
    assert bad_mut.status_code == 409

    # Delete custom template cleanly
    d = client.delete(f"/api/v1/templates/{tid}", headers=headers)
    assert d.status_code == 200


def test_cms_core_document_lifecycle_and_invariants():
    headers = _auth_headers()
    tpls = client.get("/api/v1/templates?target_type=DEV_BLOG").json()["items"]
    blog_tpl_id = tpls[0]["template_id"]

    # Create draft
    created = client.post(
        "/api/v1/documents",
        json={
            "title": "Guia practica de FastAPI en UPChiapas",
            "content_type": "DEV_BLOG",
            "template_id": blog_tpl_id,
            "metadata_values": {"categoria": "Backend", "reading_time": 5},
            "canvas_blocks": [
                {"block_type": "HEADING", "order_index": 1, "content_payload": {"text": "Introduccion a FastAPI"}},
                {"block_type": "PARAGRAPH", "order_index": 2, "content_payload": {"text": "Construyendo una API REST profesional con Pydantic v2 y OpenAPI 3.1."}},
            ],
        },
        headers={**headers, "Idempotency-Key": "doc-create-001"},
    )
    assert created.status_code == 201
    doc_id = created.json()["document_id"]
    assert created.json()["status"] == "BORRADOR"

    # Metrics before publish -> 409
    assert client.get(f"/api/v1/documents/{doc_id}/metrics").status_code == 409

    # Submit review -> EN_REVISION with automatic audit report
    rev = client.post(f"/api/v1/documents/{doc_id}/submit-review", headers=headers)
    assert rev.status_code == 200
    assert rev.json()["status"] == "EN_REVISION"
    assert rev.json()["latest_review"] is not None

    # Publish -> PUBLICADO + frozen_template
    pub = client.post(
        f"/api/v1/documents/{doc_id}/publish",
        json={"override_review_warnings": True},
        headers=headers,
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "PUBLICADO"
    assert pub.json()["frozen_template"] is not None

    # Metrics after publish -> 200
    met = client.get(f"/api/v1/documents/{doc_id}/metrics")
    assert met.status_code == 200

    # Delete published -> 409 (Invariante 3)
    assert client.delete(f"/api/v1/documents/{doc_id}", headers=headers).status_code == 409

    # Edit published when allow_published_edit == false -> 409 (Invariante 5)
    assert (
        client.put(
            f"/api/v1/documents/{doc_id}",
            json={
                "title": "Intento de edicion",
                "slug": created.json()["slug"],
                "metadata_values": {"categoria": "Backend", "reading_time": 5},
                "canvas_blocks": [],
            },
            headers=headers,
        ).status_code
        == 409
    )

    # Archive -> ARCHIVADO terminal
    arc = client.post(f"/api/v1/documents/{doc_id}/archive", headers=headers)
    assert arc.status_code == 200 and arc.json()["status"] == "ARCHIVADO"


def test_landing_and_blog_crud_and_metrics():
    headers = _auth_headers()
    # Create skill
    sk = client.post(
        "/api/v1/landing/skills",
        json={"name": "TypeScript", "icon_url": "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/typescript/typescript-original.svg", "category": "Frontend"},
        headers=headers,
    )
    assert sk.status_code == 201
    assert client.delete(f"/api/v1/landing/skills/{sk.json()['id']}", headers=headers).status_code == 204

    # Create & edit & delete blog post
    bp = client.post(
        "/api/v1/blog/posts",
        json={
            "titulo": "Despliegue de mi primer CMS",
            "contenido": "Hoy desplegue mi CMS completo con FastAPI y React en produccion.",
            "imagen": "/site/imagenes/perfil.jpeg",
            "categoria": "Web",
            "destacado": True,
            "status": "PUBLICADO",
        },
        headers=headers,
    )
    assert bp.status_code == 201
    pid = bp.json()["id"]
    upd = client.put(f"/api/v1/blog/posts/{pid}", json={"titulo": "Despliegue de mi CMS v2"}, headers=headers)
    assert upd.status_code == 200 and upd.json()["titulo"] == "Despliegue de mi CMS v2"
    assert client.delete(f"/api/v1/blog/posts/{pid}", headers=headers).status_code == 204

    # Media upload validation (PNG signature + alt_text)
    fake_bad = client.post(
        "/api/v1/media",
        files={"file": ("bad.txt", b"not an image", "text/plain")},
        data={"alt_text": "Prueba invalida"},
        headers=headers,
    )
    assert fake_bad.status_code == 415

    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    ok_img = client.post(
        "/api/v1/media",
        files={"file": ("demo.png", png_bytes, "image/png")},
        data={"alt_text": "Captura de prueba de Harumi"},
        headers=headers,
    )
    assert ok_img.status_code == 201
    assert client.delete(f"/api/v1/media/{ok_img.json()['id']}", headers=headers).status_code == 204

    # Metrics API (2nd logical API)
    ev = client.post(
        "/api/v1/metrics/events",
        json={"site_slug": "landing", "path": "/site/landing/", "dwell_seconds": 180, "referrer": "github.com"},
    )
    assert ev.status_code == 201
    summary = client.get("/api/v1/metrics/summary?days=14")
    assert summary.status_code == 200
    assert summary.json()["total_views"] > 0
    assert len(summary.json()["sites"]) == 2
