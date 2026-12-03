from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import IdempotencyRecord


def lookup_idempotency(db: Session, key: str | None, method: str, path: str) -> tuple[int, Any] | None:
    if not key:
        return None
    record = db.get(IdempotencyRecord, f"{method}:{path}:{key}")
    if not record:
        return None
    now = datetime.now(timezone.utc)
    expires = record.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < now:
        db.delete(record)
        db.commit()
        return None
    return record.status_code, json.loads(record.response_json)


def store_idempotency(
    db: Session,
    key: str | None,
    method: str,
    path: str,
    status_code: int,
    payload: Any,
    ttl_hours: int = 24,
) -> None:
    if not key:
        return
    composite = f"{method}:{path}:{key}"
    expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    existing = db.get(IdempotencyRecord, composite)
    serialized = json.dumps(payload, default=str, ensure_ascii=False)
    if existing:
        existing.status_code = status_code
        existing.response_json = serialized
        existing.expires_at = expires_at
    else:
        db.add(
            IdempotencyRecord(
                id=composite,
                key=key,
                method=method,
                path=path,
                status_code=status_code,
                response_json=serialized,
                expires_at=expires_at,
            )
        )
    db.commit()
