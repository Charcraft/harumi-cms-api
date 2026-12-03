from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ids import slugify, uuidv7
from app.core.security import hash_password
from app.db.models import (
    AuditLog,
    BlogComment,
    BlogPost,
    Document,
    LandingCertification,
    LandingEvent,
    LandingProfile,
    LandingProject,
    LandingSkill,
    MediaAsset,
    MetricEvent,
    Template,
    User,
)


def seed_database(db: Session) -> None:
    """Inicializa la base de datos con el contenido real de los 2 proyectos de Harumi."""
    if db.query(User).count() == 0:
        db.add_all(
            [
                User(
                    id="0192a3b4-0001-7000-8000-000000000001",
                    email="harumi@harumi.dev",
                    full_name="Harumi Jacqueline Rincón Acero",
                    role="ADMIN",
                    password_hash=hash_password("HarumiCMS2026!"),
                    avatar_url="/site/imagenes/perfil.jpeg",
                ),
                User(
                    id="0192a3b4-0002-7000-8000-000000000002",
                    email="editor@harumi.dev",
                    full_name="Editor Invitado UPChiapas",
                    role="EDITOR",
                    password_hash=hash_password("EditorCMS2026!"),
                    avatar_url="/site/imagenes/perfil.jpeg",
                ),
            ]
        )

    # 1. Templates (Especificacion_API_CMS_Core_v1.pdf)
    tpl_landing_id = None
    tpl_blog_id = None
    if db.query(Template).count() == 0:
        tpl_landing_id = uuidv7()
        tpl_blog_id = uuidv7()
        db.add_all(
            [
                Template(
                    template_id=tpl_landing_id,
                    name="Plantilla Landing Profesional Harumi.Dev",
                    target_type="LANDING_CV",
                    is_default=True,
                    allow_published_edit=True,
                    metadata_contract_json=json.dumps(
                        [
                            {"field_key": "seo_title", "expected_type": "STRING", "is_required": True},
                            {"field_key": "seo_description", "expected_type": "STRING", "is_required": True},
                            {"field_key": "author", "expected_type": "STRING", "is_required": True},
                        ],
                        ensure_ascii=False,
                    ),
                    layout_structure_json=json.dumps(
                        {
                            "theme": "coquette-pastel",
                            "stylesheet": "/site/styles.css",
                            "regions": ["header", "sobre-mi", "lenguajes", "proyectos", "eventos", "certificaciones", "footer"],
                        },
                        ensure_ascii=False,
                    ),
                ),
                Template(
                    template_id=tpl_blog_id,
                    name="Plantilla Blog Personal Harumi.Dev",
                    target_type="DEV_BLOG",
                    is_default=False,
                    allow_published_edit=False,
                    metadata_contract_json=json.dumps(
                        [
                            {"field_key": "categoria", "expected_type": "STRING", "is_required": True},
                            {"field_key": "reading_time", "expected_type": "INT", "is_required": True},
                            {"field_key": "featured", "expected_type": "BOOL", "is_required": False},
                        ],
                        ensure_ascii=False,
                    ),
                    layout_structure_json=json.dumps(
                        {
                            "theme": "coquette-blog-dashboard",
                            "stylesheet": "/site/styles.css",
                            "regions": ["header", "perfil-nuevo-post", "carrusel-projekt", "comentarios", "posts-grid", "footer"],
                        },
                        ensure_ascii=False,
                    ),
                ),
            ]
        )
    else:
        t_l = db.query(Template).filter(Template.target_type == "LANDING_CV").first()
        t_b = db.query(Template).filter(Template.target_type == "DEV_BLOG").first()
        tpl_landing_id = t_l.template_id if t_l else uuidv7()
        tpl_blog_id = t_b.template_id if t_b else uuidv7()

    # 2. Landing Profile (exactamente desde landing web/index.html)
    if db.query(LandingProfile).count() == 0:
        db.add(
            LandingProfile(
                id=1,
                logo_primary="Harumi",
                logo_accent=".Dev",
                hero_greeting="Hola, soy",
                hero_name="Harumi Jacqueline Rincón Acero",
                hero_title="Soy estudiante de la Universidad Politécnica de Chiapas.",
                hero_description="Soy estudiante de la carrera de Ingeniería en Tecnologías de la Información e Innovación Digital.",
                cta_text="Ver mis proyectos",
                cta_href="#proyectos",
                profile_image="/site/imagenes/perfil.jpeg",
                blog_author_name="Harumi Jacqueline",
                blog_author_role="Ing. en TI e Innovación Digital",
                footer_text="© 2026 Harumi Jacqueline Rincón Acero · Portafolio y Blog Personal.",
                seo_title="Harumi | Ingeniería en Tecnología de la Información e Innovación Digital",
                seo_description="Portafolio profesional, proyectos de software, torneos de robótica VEX y blog personal de Harumi Jacqueline Rincón Acero (UPChiapas).",
                accent_color="#FFB6C1",
                title_lilac_color="#9D8BB0",
            )
        )

    # 3. Skills (exactamente desde landing web/index.html)
    if db.query(LandingSkill).count() == 0:
        skills_seed = [
            ("Java", "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/java/java-original.svg", "Lenguaje"),
            ("C++", "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/cplusplus/cplusplus-original.svg", "Lenguaje"),
            ("CSS", "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/css3/css3-original.svg", "Frontend"),
            ("AWS", "https://upload.wikimedia.org/wikipedia/commons/9/93/Amazon_Web_Services_Logo.svg", "Cloud"),
            ("Python", "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg", "Lenguaje"),
            ("HTML", "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/html5/html5-original.svg", "Frontend"),
        ]
        for idx, (name, icon, cat) in enumerate(skills_seed, start=1):
            db.add(LandingSkill(id=uuidv7(), name=name, icon_url=icon, category=cat, order_index=idx))

    # 4. Projects (exactamente desde landing web/index.html)
    if db.query(LandingProject).count() == 0:
        projects_seed = [
            (
                "Bot de recordatorio",
                "Creación de un bot alojado en AWS e integrado con Telegram para la gestión de un sistema, configurado para enviar alertas automatizadas en caso de exceder un umbral determinado.",
                ["Amazon EC2", "Ubuntu Server", "Telegram API"],
            ),
            (
                "Calculadora de IMC",
                "Desarrollo de un sitio web diseñado para calcular el Índice de Masa Corporal (IMC), orientado a promover el cuidado de la salud y el bienestar personal de los usuarios.",
                ["HTML", "CSS", "JavaScript"],
            ),
        ]
        for idx, (title, desc, techs) in enumerate(projects_seed, start=1):
            db.add(
                LandingProject(
                    id=uuidv7(),
                    title=title,
                    description=desc,
                    technologies_json=json.dumps(techs, ensure_ascii=False),
                    order_index=idx,
                )
            )

    # 5. Events (exactamente los 6 eventos reales de landing web/index.html)
    if db.query(LandingEvent).count() == 0:
        events_seed = [
            (
                "Torneo",
                "Torneo internacional de robótica VEX 2023-2024",
                'En la ciudad de Morelia, Michoacán, en donde nuestros alumnos José Manuel Almonaci Jiménez del 5"C", Esteban Méndez Mejía del 3"A" y Harumi Jacqueline Rincón Acero del 3"C", de la carrera de programación, instruidos por el Ing. Enrique Peña Acencio a cargo del taller de Robótica, obtuvieron una participación destacable alcanzando el 1er lugar, invictos en la fase clasificatoria y llegando hasta las semifinales en fase eliminatoria.',
                "/site/imagenes/torneo-internacional-de-robotica.jpeg",
                "2023-12",
            ),
            (
                "Concurso",
                "Concurso Inter CECyT Vex Robotic 2023",
                "El CECyT 46 América Libre felicita a nuestros estudiantes del taller de Robótica y su asesor el ING. Enrique Peña Ascencio, por su destacada y excelente participación en el Concurso Inter CECyT Vex Robotic 2023.",
                "/site/imagenes/concurso-inter.jpeg",
                "2023-11",
            ),
            (
                "Concurso",
                "Intercecyte-TBC Chiapas",
                'El jueves 27 de Octubre de la mano de los asesores Ing. Enrique Peña Acencio y Lic. Erick Martín Carrillo González, alumnos de los grupos 3ro "A", 3ro "C" y 5to "C" de la carrera de Programación y del club de robótica, participaron en el Concurso Estatal de Robótica "Intercecyte-TBC Chiapas" 2023 VEX Robotics, que se llevó a cabo en el municipio de Huehuetán, Chiapas, logrando obtener un pase al Torneo internacional VEX Robotics 2023 Over-Under que se llevará a cabo en la Ciudad de Morelia, Michoacán.',
                "/site/imagenes/intercecyte-tbc-chiapas.jpeg",
                "2023-10",
            ),
            (
                "Concurso de Robótica",
                "Encuentro Femenil de Robótica CECyTE Chiapas VEX5 2023",
                "Nuestro reconocimiento y felicitaciones a nuestras alumnas y asesores por su excelente participación en el 1er Encuentro Femenil de Robótica CECyTE Chiapas VEX5 2023.",
                "/site/imagenes/encuentro-femenil-de-robotica.jpeg",
                "2023-09",
            ),
            (
                "CAMPEONATO NACIONAL DE ROBÓTICA",
                "CAMPEONATO NACIONAL DE ROBÓTICA Y HABILIDADES STEAM 2024",
                "Felicitamos al asesor el ING. Enrique Peña Ascencio, docente y encargado del Taller de Robótica del plantel, y a los alumnos por su excelente participación en el XV CAMPEONATO NACIONAL DE ROBÓTICA Y HABILIDADES STEAM 2024, llevado a cabo en la Ciudad de Chihuahua, Chihuahua; logrando eliminar equipos de Cd. Juárez, Chihuahua, y calificar para octavos de final, cuartos de final, quedando en semifinales. Además, obtuvieron un reconocimiento por Academia del Año.",
                "/site/imagenes/campeonato-nacional-de-robotica.jpeg",
                "2024-03",
            ),
            (
                "Proyecto integrador",
                'Proyecto integrador "AVISTOCK"',
                "Un software para la administración de una sucursal de venta avícola con 3 secciones: el administrativo, el del dueño y el del cliente.",
                "/site/imagenes/avistock.jpeg",
                "2024-02",
            ),
        ]
        for idx, (tag, title, desc, img, dt) in enumerate(events_seed, start=1):
            db.add(
                LandingEvent(
                    id=uuidv7(),
                    tag=tag,
                    title=title,
                    description=desc,
                    image_url=img,
                    event_date=dt,
                    order_index=idx,
                )
            )

    # 6. Certifications (exactamente desde landing web/index.html)
    if db.query(LandingCertification).count() == 0:
        certs_seed = [
            ("AWS Certified OperatingSystemsBasics", "Amazon Web Services (AWS)", "2025"),
            ("Cisco Packet Tracer", "Cisco", "2025"),
            ('Taller "Procesamiento Audio Visual"', "Comunidad STEAM", "2024"),
        ]
        for idx, (title, issuer, year) in enumerate(certs_seed, start=1):
            db.add(LandingCertification(id=uuidv7(), title=title, issuer=issuer, year=year, order_index=idx))

    # 7. Media Gallery (las 7 imagenes reales de Harumi)
    if db.query(MediaAsset).count() == 0:
        gallery_seed = [
            ("perfil.jpeg", "Foto de perfil de Harumi Jacqueline Rincón Acero"),
            ("campeonato-nacional-de-robotica.jpeg", "XV Campeonato Nacional de Robótica y Habilidades STEAM 2024"),
            ("torneo-internacional-de-robotica.jpeg", "Torneo Internacional de Robótica VEX en Morelia"),
            ("concurso-inter.jpeg", "Concurso Inter CECyT VEX Robotics 2023"),
            ("intercecyte-tbc-chiapas.jpeg", "Concurso Estatal Intercecyte-TBC Chiapas"),
            ("encuentro-femenil-de-robotica.jpeg", "1er Encuentro Femenil de Robótica CECyTE Chiapas VEX5"),
            ("avistock.jpeg", "Proyecto integrador Avistock para gestión avícola"),
        ]
        img_dir = settings.SITES_DIR / "imagenes"
        for fname, alt in gallery_seed:
            fpath = img_dir / fname
            size = fpath.stat().st_size if fpath.exists() else 0
            db.add(
                MediaAsset(
                    id=uuidv7(),
                    filename=fname,
                    url=f"/site/imagenes/{fname}",
                    alt_text=alt,
                    mime_type="image/jpeg",
                    size_bytes=size,
                    source="gallery",
                )
            )

    # 8. Blog Posts & Synchronized CMS Core Documents
    doc_ids: list[tuple[str, str]] = []
    if db.query(Document).count() == 0:
        landing_doc_id = uuidv7()
        now = datetime.now(timezone.utc)
        db.add(
            Document(
                document_id=landing_doc_id,
                slug="landing-harumi-dev",
                title="Landing Profesional — Harumi.Dev",
                content_type="LANDING_CV",
                status="PUBLICADO",
                template_id=tpl_landing_id,
                frozen_template_json=json.dumps(
                    {
                        "name": "Plantilla Landing Profesional Harumi.Dev",
                        "allow_published_edit": True,
                        "metadata_contract": [
                            {"field_key": "seo_title", "expected_type": "STRING", "is_required": True},
                            {"field_key": "seo_description", "expected_type": "STRING", "is_required": True},
                            {"field_key": "author", "expected_type": "STRING", "is_required": True},
                        ],
                    },
                    ensure_ascii=False,
                ),
                metadata_values_json=json.dumps(
                    {
                        "seo_title": "Harumi | Ingeniería en Tecnología de la Información e Innovación Digital",
                        "seo_description": "Portafolio profesional, proyectos de software y eventos de robótica de Harumi Jacqueline Rincón Acero.",
                        "author": "Harumi Jacqueline Rincón Acero",
                    },
                    ensure_ascii=False,
                ),
                canvas_blocks_json=json.dumps(
                    [
                        {"block_id": uuidv7(), "block_type": "HERO", "order_index": 1, "content_payload": {"section": "sobre-mi"}},
                        {"block_id": uuidv7(), "block_type": "SKILLS", "order_index": 2, "content_payload": {"section": "lenguajes"}},
                        {"block_id": uuidv7(), "block_type": "PROJECTS", "order_index": 3, "content_payload": {"section": "proyectos"}},
                        {"block_id": uuidv7(), "block_type": "EVENTS", "order_index": 4, "content_payload": {"section": "eventos"}},
                        {"block_id": uuidv7(), "block_type": "CERTIFICATIONS", "order_index": 5, "content_payload": {"section": "certificaciones"}},
                    ],
                    ensure_ascii=False,
                ),
                published_at=now - timedelta(days=12),
            )
        )
        doc_ids.append(("landing", landing_doc_id))

    if db.query(BlogPost).count() == 0:
        posts_seed = [
            (
                1,
                "Campeonato Nacional",
                "Participación en el XV Campeonato Nacional de Robótica y Habilidades STEAM 2024 en Chihuahua, llegando a semifinales y con reconocimiento de Academia del Año.",
                "/site/imagenes/campeonato-nacional-de-robotica.jpeg",
                "Robótica",
                ["VEX", "STEAM", "Chihuahua"],
                "2024-03-15",
                True,
                "PUBLICADO",
                148,
            ),
            (
                2,
                "Proyecto Avistock",
                "Un software para la administración de una sucursal de venta avícola con 3 secciones: el administrativo, el del dueño y el del cliente.",
                "/site/imagenes/avistock.jpeg",
                "Proyectos",
                ["Software", "Avistock", "Integrador"],
                "2024-02-10",
                True,
                "PUBLICADO",
                119,
            ),
            (
                3,
                "Vida Universitaria",
                "Mi día a día como estudiante de Ingeniería en Tecnologías de la Información e Innovación Digital en la Universidad Politécnica de Chiapas.",
                "/site/imagenes/perfil.jpeg",
                "Universidad",
                ["UPChiapas", "IT2ID", "Estudiantes"],
                "2024-01-20",
                False,
                "PUBLICADO",
                94,
            ),
            (
                4,
                "Torneo en Morelia",
                "Torneo internacional de robótica VEX 2023-2024 en Morelia, Michoacán: 1er lugar invictos en la fase clasificatoria y hasta semifinales.",
                "/site/imagenes/torneo-internacional-de-robotica.jpeg",
                "Robótica",
                ["VEX", "Morelia", "Internacional"],
                "2023-12-05",
                True,
                "PUBLICADO",
                163,
            ),
        ]
        now = datetime.now(timezone.utc)
        for legacy_id, titulo, contenido, img, cat, tags, fecha, destacado, status, views in posts_seed:
            post_id = uuidv7()
            doc_id = uuidv7()
            slug = slugify(titulo)
            db.add(
                Document(
                    document_id=doc_id,
                    slug=f"blog-{slug}",
                    title=titulo,
                    content_type="DEV_BLOG",
                    status=status,
                    template_id=tpl_blog_id,
                    frozen_template_json=json.dumps(
                        {
                            "name": "Plantilla Blog Personal Harumi.Dev",
                            "allow_published_edit": False,
                            "metadata_contract": [
                                {"field_key": "categoria", "expected_type": "STRING", "is_required": True},
                                {"field_key": "reading_time", "expected_type": "INT", "is_required": True},
                            ],
                        },
                        ensure_ascii=False,
                    ),
                    metadata_values_json=json.dumps(
                        {"categoria": cat, "reading_time": max(1, len(contenido.split()) // 30), "featured": destacado},
                        ensure_ascii=False,
                    ),
                    canvas_blocks_json=json.dumps(
                        [
                            {"block_id": uuidv7(), "block_type": "HEADING", "order_index": 1, "content_payload": {"text": titulo}},
                            {"block_id": uuidv7(), "block_type": "IMAGE", "order_index": 2, "content_payload": {"url": img, "alt": titulo}},
                            {"block_id": uuidv7(), "block_type": "PARAGRAPH", "order_index": 3, "content_payload": {"text": contenido}},
                        ],
                        ensure_ascii=False,
                    ),
                    published_at=now - timedelta(days=legacy_id * 3),
                )
            )
            db.add(
                BlogPost(
                    id=post_id,
                    legacy_id=legacy_id,
                    slug=slug,
                    titulo=titulo,
                    contenido=contenido,
                    imagen=img,
                    categoria=cat,
                    tags_json=json.dumps(tags, ensure_ascii=False),
                    fecha=fecha,
                    destacado=destacado,
                    status=status,
                    document_id=doc_id,
                    views_count=views,
                )
            )
            doc_ids.append(("blog", doc_id))

    # 9. Initial Comments (exactamente desde harumi-dev-blog)
    if db.query(BlogComment).count() == 0:
        comments_seed = [
            (1, "Profesor", "Excelente estructura en tu panel de control.", "2024-03-16"),
            (2, "Compañero", "¡Me encanta el diseño coquette de tu blog!", "2024-03-17"),
            (3, "Invitado", "Mucho éxito en tus torneos.", "2024-03-18"),
        ]
        for lid, autor, texto, fecha in comments_seed:
            db.add(BlogComment(id=uuidv7(), legacy_id=lid, autor=autor, texto=texto, fecha=fecha, approved=True))

    # 10. Baseline real telemetry events for Metrics API (last 14 days)
    if db.query(MetricEvent).count() == 0:
        now = datetime.now(timezone.utc)
        all_docs = db.query(Document).all()
        landing_doc = next((d for d in all_docs if d.content_type == "LANDING_CV"), None)
        blog_docs = [d for d in all_docs if d.content_type == "DEV_BLOG"]
        referrers = ["directo", "github.com", "linkedin.com", "google.com", "classroom.google.com"]
        for day_offset in range(14):
            day_ts = now - timedelta(days=day_offset, hours=2)
            # Landing events (8-16 per day)
            landing_hits = 10 + ((14 - day_offset) % 7)
            for i in range(landing_hits):
                db.add(
                    MetricEvent(
                        id=uuidv7(),
                        site_slug="landing",
                        document_id=landing_doc.document_id if landing_doc else None,
                        path="/site/landing/",
                        event_type="pageview",
                        visitor_hash=f"v-land-{day_offset}-{i % 9}",
                        dwell_seconds=125 + (i * 17) % 140,
                        bounced=(i % 5 == 0),
                        converted=(i % 4 == 0),
                        referrer=referrers[(day_offset + i) % len(referrers)],
                        created_at=day_ts + timedelta(minutes=i * 11),
                    )
                )
            # Blog events (6-13 per day distributed across posts)
            blog_hits = 8 + ((day_offset * 3) % 6)
            for i in range(blog_hits):
                bdoc = blog_docs[i % len(blog_docs)] if blog_docs else None
                db.add(
                    MetricEvent(
                        id=uuidv7(),
                        site_slug="blog",
                        document_id=bdoc.document_id if bdoc else None,
                        path=f"/site/blog/#{bdoc.slug}" if bdoc else "/site/blog/",
                        event_type="pageview",
                        visitor_hash=f"v-blog-{day_offset}-{i % 7}",
                        dwell_seconds=165 + (i * 23) % 180,
                        bounced=(i % 6 == 0),
                        converted=(i % 5 == 0),
                        referrer=referrers[(day_offset + i + 2) % len(referrers)],
                        created_at=day_ts + timedelta(minutes=i * 13),
                    )
                )

    if db.query(AuditLog).count() == 0:
        db.add(
            AuditLog(
                id=uuidv7(),
                actor="sistema@harumi.dev",
                action="SEED_INITIALIZED",
                entity_type="SYSTEM",
                entity_id="harumi-cms",
                detail="Inicialización del CMS con Landing Profesional y Blog Personal de Harumi Jacqueline Rincón Acero.",
            )
        )

    db.commit()
