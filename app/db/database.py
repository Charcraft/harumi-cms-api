from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Generator

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger("harumi_cms.db")


class Base(DeclarativeBase):
    pass


_last_blob_etag: str | None = None
_last_blob_check_ts: float = 0.0


def _blob_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {settings.BLOB_READ_WRITE_TOKEN}",
        "x-api-version": "7",
    }
    if extra:
        headers.update(extra)
    return headers


def refresh_sqlite_from_blob(force: bool = False) -> bool:
    """Descarga la version mas reciente de SQLite desde Vercel Blob si cambio."""
    global _last_blob_etag, _last_blob_check_ts
    if settings.DATABASE_URL or not settings.BLOB_READ_WRITE_TOKEN:
        return False
    now = time.monotonic()
    if not force and (now - _last_blob_check_ts) < 2.0:
        return False
    _last_blob_check_ts = now
    db_path = Path(settings.SQLITE_DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(
                "https://blob.vercel-storage.com",
                params={"prefix": settings.BLOB_STATE_PATH, "limit": "5"},
                headers=_blob_headers(),
            )
            if resp.status_code != 200:
                return False
            blobs = resp.json().get("blobs", [])
            match = next((b for b in blobs if b.get("pathname") == settings.BLOB_STATE_PATH), None)
            if not match:
                return False
            marker = f"{match.get('uploadedAt')}:{match.get('size')}"
            if _last_blob_etag == marker and db_path.exists():
                return False
            file_resp = client.get(match["url"], headers={"Cache-Control": "no-cache"})
            if file_resp.status_code == 200 and file_resp.content.startswith(b"SQLite format 3"):
                try:
                    engine.dispose()
                except Exception:
                    pass
                tmp_path = db_path.with_suffix(".db.tmp")
                tmp_path.write_bytes(file_resp.content)
                tmp_path.replace(db_path)
                _last_blob_etag = marker
                logger.info("SQLite actualizado desde Vercel Blob (%d bytes)", len(file_resp.content))
                return True
    except Exception as exc:
        logger.warning("No se pudo restaurar SQLite desde Vercel Blob: %s", exc)
    return False


def sync_sqlite_to_blob() -> None:
    global _last_blob_etag, _last_blob_check_ts
    if settings.DATABASE_URL or not settings.BLOB_READ_WRITE_TOKEN:
        return
    db_path = Path(settings.SQLITE_DB_PATH)
    if not db_path.exists():
        return
    try:
        engine.dispose()
    except Exception:
        pass
    try:
        raw = db_path.read_bytes()
        with httpx.Client(timeout=10.0) as client:
            resp = client.put(
                f"https://blob.vercel-storage.com/{settings.BLOB_STATE_PATH}",
                content=raw,
                headers=_blob_headers(
                    {
                        "Content-Type": "application/octet-stream",
                        "x-add-random-suffix": "0",
                        "x-allow-overwrite": "1",
                        "x-cache-control-max-age": "0",
                    }
                ),
            )
            if resp.status_code in (200, 201):
                _last_blob_check_ts = time.monotonic()
                _last_blob_etag = None
    except Exception as exc:
        logger.warning("No se pudo sincronizar SQLite hacia Vercel Blob: %s", exc)


def upload_bytes_to_blob(pathname: str, data: bytes, content_type: str) -> str | None:
    if not settings.BLOB_READ_WRITE_TOKEN:
        return None
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.put(
                f"https://blob.vercel-storage.com/{pathname}",
                content=data,
                headers=_blob_headers(
                    {
                        "Content-Type": content_type,
                        "x-add-random-suffix": "1",
                        "x-cache-control-max-age": "31536000",
                    }
                ),
            )
            if resp.status_code in (200, 201):
                return resp.json().get("url")
    except Exception as exc:
        logger.warning("Fallo subida a Vercel Blob: %s", exc)
    return None


def _build_engine():
    if settings.DATABASE_URL:
        return create_engine(settings.DATABASE_URL, pool_pre_ping=True, future=True)
    db_path = Path(settings.SQLITE_DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )


engine = _build_engine()
refresh_sqlite_from_blob(force=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
