"""Search history persistence."""

from __future__ import annotations

from sqlalchemy import select

from app.extensions import db
from app.models.search_history import SearchHistory

DEFAULT_HISTORY_LIMIT = 20
MAX_HISTORY_LIMIT = 100
STATUS_SUCCESS = "success"
STATUS_NOT_FOUND = "not_found"
STATUS_PROVIDER_ERROR = "provider_error"


def record_search(
    *,
    query_text: str,
    matched_count: int,
    status: str,
    selected_destination_id: int | None = None,
) -> SearchHistory:
    """Append one lookup event and commit it."""
    cleaned = query_text.strip()
    entry = SearchHistory(
        query_text=cleaned,
        normalized_query=cleaned.lower(),
        matched_count=matched_count,
        selected_destination_id=selected_destination_id,
        status=status,
    )
    db.session.add(entry)
    db.session.commit()
    return entry


def list_search_history(*, limit: int = DEFAULT_HISTORY_LIMIT) -> list[SearchHistory]:
    """Return newest history rows first."""
    safe_limit = max(1, min(limit, MAX_HISTORY_LIMIT))
    statement = (
        select(SearchHistory)
        .order_by(SearchHistory.created_at.desc(), SearchHistory.id.desc())
        .limit(safe_limit)
    )
    return list(db.session.scalars(statement))
