from __future__ import annotations

import secrets
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ids import uuidv7
from app.core.problems import ProblemDetailError
from app.db.database import upload_bytes_to_blob
from app.db.models import MediaAsset
from app.schemas.media import MediaAssetOut
from app.services.cms_core_service import log_audit

ALLOWED_MAGIC: list[tuple[bytes, str, str]] = [
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    (b"RIFF", "image/webp", ".webp"),
    (b"GIF87a", "image/gif", ".gif"),
    (b"GIF89a", "image/gif", ".gif"),
]


def _detect_real_mime(data: bytes) -> tuple[str, str] | None:
    for sig, mime, ext in ALLOWED_MAGIC:
        if data.startswith(sig):
            if sig == b"RIFF" and b"WEBP" not in data[:16]:
                continue
            return mime, ext
    return None


def list_media(db: Session) -> list[MediaAssetOut]:
    rows = db.query(MediaAsset).order_by(MediaAsset.created_at.desc()).all()
    return [
        MediaAssetOut(
            id=r.id,
            filename=r.filename,
            url=r.url,
            alt_text=r.alt_text,
            mime_type=r.mime_type,
            size_bytes=r.size_bytes,
            source=r.source,
            created_at=r.created_at,
        )
        for r in rows
    ]


async def upload_media(db: Session, file: UploadFile, alt_text: str, actor: str) -> MediaAssetOut:
    alt_clean = (alt_text or "").strip()
    if len(alt_clean) < 3:
        raise ProblemDetailError(
            status=422,
            title="Texto alternativo obligatorio",
            detail="Toda imagen subida debe incluir alt_text descriptivo (minimo 3 caracteres) para accesibilidad.",
        )
    data = await file.read()
    if not data:
        raise ProblemDetailError(status=400, title="Archivo vacio", detail="El archivo enviado no contiene datos.")
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise ProblemDetailError(status=413, title="Archivo demasiado grande", detail="El limite maximo por imagen es 5 MB.")

    detected = _detect_real_mime(data)
    if not detected:
        raise ProblemDetailError(
            status=415,
            title="Formato no permitido",
            detail="Solo se admiten imagenes reales JPEG, PNG, WEBP o GIF (verificadas por firma binaria).",
        )
    real_mime, ext = detected
    safe_name = f"media-{secrets.token_hex(8)}{ext}"

    blob_url = upload_bytes_to_blob(f"harumi-cms/media/{safe_name}", data, real_mime)
    if blob_url:
        public_url = blob_url
    else:
        settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        dest: Path = settings.UPLOADS_DIR / safe_name
        dest.write_bytes(data)
        public_url = f"/uploads/{safe_name}"

    asset = MediaAsset(
        id=uuidv7(),
        filename=file.filename or safe_name,
        url=public_url,
        alt_text=alt_clean,
        mime_type=real_mime,
        size_bytes=len(data),
        source="upload",
    )
    db.add(asset)
    log_audit(db, actor, "MEDIA_UPLOADED", "MediaAsset", asset.id, f"{asset.filename} ({real_mime})")
    db.commit()
    db.refresh(asset)
    return MediaAssetOut(
        id=asset.id,
        filename=asset.filename,
        url=asset.url,
        alt_text=asset.alt_text,
        mime_type=asset.mime_type,
        size_bytes=asset.size_bytes,
        source=asset.source,
        created_at=asset.created_at,
    )


def delete_media(db: Session, media_id: str, actor: str) -> None:
    asset = db.get(MediaAsset, media_id)
    if not asset:
        raise ProblemDetailError(status=404, title="Recurso no encontrado", detail=f"No existe media {media_id}.")
    if asset.source == "gallery":
        raise ProblemDetailError(
            status=409,
            title="Recurso base protegido",
            detail="Las fotografias originales del portafolio de Harumi estan protegidas contra borrado accidental.",
        )
    db.delete(asset)
    log_audit(db, actor, "MEDIA_DELETED", "MediaAsset", media_id, asset.filename)
    db.commit()
