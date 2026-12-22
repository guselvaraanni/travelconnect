"""Read and write normalized provider payloads in PostgreSQL."""

from __future__ import annotations

from datetime import timedelta, timezone
from typing import Any

from sqlalchemy import select

from app.extensions import db
from app.models.destination import utc_now
from app.models.external_cache import ExternalCache
from app.utils.logger import get_logger

logger = get_logger("travelconnect.cache")


def get_cached(cache_key: str) -> Any | None:
    """Return a cached payload when it exists and has not expired."""
    row = db.session.scalar(
        select(ExternalCache).where(ExternalCache.cache_key == cache_key)
    )
    if row is None:
        logger.info("cache miss key=%s", cache_key)
        return None

    expires_at = row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= utc_now():
        logger.info("cache expired key=%s", cache_key)
        return None

    logger.info("cache hit key=%s provider=%s", cache_key, row.provider)
    return row.payload


def set_cached(
    cache_key: str,
    payload: Any,
    *,
    provider: str,
    ttl_seconds: int,
) -> None:
    """Insert or replace a cache row."""
    expires_at = utc_now() + timedelta(seconds=max(1, ttl_seconds))
    row = db.session.scalar(
        select(ExternalCache).where(ExternalCache.cache_key == cache_key)
    )
    if row is None:
        row = ExternalCache(cache_key=cache_key)
        db.session.add(row)

    row.provider = provider
    row.payload = payload
    row.expires_at = expires_at
    db.session.commit()
    logger.info(
        "cache store key=%s provider=%s ttl_seconds=%s",
        cache_key,
        provider,
        ttl_seconds,
    )
