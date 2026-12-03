from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class MediaAssetOut(BaseModel):
    id: str
    filename: str
    url: str
    alt_text: str
    mime_type: str
    size_bytes: int
    source: str
    created_at: datetime
