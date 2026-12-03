from __future__ import annotations

import os
from pathlib import Path


class Settings:
    APP_NAME: str = "Harumi.Dev CMS Core & Metrics API"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    IS_VERCEL: bool = os.getenv("VERCEL") == "1"

    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    SITES_DIR: Path = BASE_DIR / "sites"

    DATABASE_URL: str | None = os.getenv("DATABASE_URL")
    SQLITE_DB_PATH: str = os.getenv(
        "SQLITE_DB_PATH",
        "/tmp/harumi_cms.db" if os.getenv("VERCEL") == "1" else str(Path(__file__).resolve().parent.parent.parent / "data" / "harumi_cms.db"),
    )
    UPLOADS_DIR: Path = Path(
        os.getenv(
            "UPLOADS_DIR",
            "/tmp/harumi_uploads" if os.getenv("VERCEL") == "1" else str(Path(__file__).resolve().parent.parent.parent / "data" / "uploads"),
        )
    )

    BLOB_READ_WRITE_TOKEN: str | None = os.getenv("BLOB_READ_WRITE_TOKEN")
    BLOB_STATE_PATH: str = os.getenv("BLOB_STATE_PATH", "harumi-cms/state/harumi_cms.db")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "harumi-dev-cms-upchiapas-2026-secret-key-v1")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_MINUTES: int = int(os.getenv("JWT_ACCESS_MINUTES", "120"))
    JWT_REFRESH_DAYS: int = int(os.getenv("JWT_REFRESH_DAYS", "7"))

    CORS_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]
    PUBLIC_API_URL: str = os.getenv("PUBLIC_API_URL", "").rstrip("/")
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB


settings = Settings()
