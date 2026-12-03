from __future__ import annotations

import os
import re
import time
import unicodedata
import uuid


def uuidv7() -> str:
    """Genera un identificador UUIDv7 (RFC 9562) ordenable cronologicamente."""
    unix_ts_ms = int(time.time() * 1000) & ((1 << 48) - 1)
    rand_a = int.from_bytes(os.urandom(2), "big") & 0x0FFF
    rand_b = int.from_bytes(os.urandom(8), "big") & ((1 << 62) - 1)
    value = (unix_ts_ms << 80) | (0x7 << 76) | (rand_a << 64) | (0x2 << 62) | rand_b
    return str(uuid.UUID(int=value))


def slugify(text: str) -> str:
    """Normaliza un texto a slug URL-safe en minusculas (^[a-z0-9]+(?:-[a-z0-9]+)*$)."""
    normalized = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", normalized.lower()).strip("-")
    return slug or f"item-{int(time.time())}"
