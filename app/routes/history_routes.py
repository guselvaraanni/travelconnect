"""Search history endpoints."""

from __future__ import annotations

from flask_openapi3 import APIBlueprint, Tag
from pydantic import BaseModel, Field

from app.schemas.response_schema import ErrorResponse, SearchHistoryItem, SearchHistoryListResponse
from app.services.history_service import (
    DEFAULT_HISTORY_LIMIT,
    MAX_HISTORY_LIMIT,
    list_search_history,
)

history_tag = Tag(
    name="search-history",
    description="Read recent destination lookups",
)
history_bp = APIBlueprint(
    "search_history",
    __name__,
    url_prefix="/api/v1",
    abp_tags=[history_tag],
)


class SearchHistoryQuery(BaseModel):
    limit: int = Field(
        default=DEFAULT_HISTORY_LIMIT,
        ge=1,
        le=MAX_HISTORY_LIMIT,
        description="Maximum number of history rows to return",
    )


@history_bp.get(
    "/search-history",
    tags=[history_tag],
    summary="List recent destination searches",
    responses={200: SearchHistoryListResponse, 422: ErrorResponse},
)
def get_search_history(query: SearchHistoryQuery):
    rows = list_search_history(limit=query.limit)
    items = [
        SearchHistoryItem(
            id=row.id,
            query_text=row.query_text,
            matched_count=row.matched_count,
            selected_destination_id=row.selected_destination_id,
            status=row.status,
            created_at=row.created_at,
        )
        for row in rows
    ]
    payload = SearchHistoryListResponse(items=items, count=len(items))
    return payload.model_dump(mode="json", exclude_none=True), 200
