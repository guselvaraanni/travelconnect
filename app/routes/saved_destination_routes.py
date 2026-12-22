"""Saved destination endpoints."""

from __future__ import annotations

from flask_openapi3 import APIBlueprint, Tag
from pydantic import BaseModel, Field

from app.models.saved_destination import SavedDestination
from app.schemas.response_schema import (
    ErrorResponse,
    SavedDestinationListResponse,
    SavedDestinationResponse,
)
from app.services.destination_service import to_geo_location
from app.services.saved_destination_service import (
    delete_saved_destination,
    list_saved_destinations,
    save_destination,
)

saved_tag = Tag(
    name="saved-destinations",
    description="Bookmark destinations and retrieve them later",
)
saved_destination_bp = APIBlueprint(
    "saved_destinations",
    __name__,
    url_prefix="/api/v1",
    abp_tags=[saved_tag],
)


class SaveDestinationBody(BaseModel):
    destination_id: int = Field(ge=1, description="Stored destination id to save")
    note: str | None = Field(default=None, max_length=500)


class SavedDestinationPath(BaseModel):
    saved_destination_id: int = Field(ge=1)


def _to_saved_response(saved: SavedDestination) -> SavedDestinationResponse:
    return SavedDestinationResponse(
        id=saved.id,
        destination_id=saved.destination_id,
        note=saved.note,
        created_at=saved.created_at,
        destination=to_geo_location(saved.destination),
    )


@saved_destination_bp.post(
    "/saved-destinations",
    tags=[saved_tag],
    summary="Save a destination",
    responses={
        201: SavedDestinationResponse,
        404: ErrorResponse,
        409: ErrorResponse,
        422: ErrorResponse,
    },
)
def create_saved_destination(body: SaveDestinationBody):
    saved = save_destination(body.destination_id, note=body.note)
    payload = _to_saved_response(saved)
    return (
        payload.model_dump(mode="json", exclude_none=True),
        201,
        {"Location": f"/api/v1/saved-destinations/{saved.id}"},
    )


@saved_destination_bp.get(
    "/saved-destinations",
    tags=[saved_tag],
    summary="List saved destinations",
    responses={200: SavedDestinationListResponse},
)
def get_saved_destinations():
    items = [_to_saved_response(item) for item in list_saved_destinations()]
    payload = SavedDestinationListResponse(items=items, count=len(items))
    return payload.model_dump(mode="json", exclude_none=True), 200


@saved_destination_bp.delete(
    "/saved-destinations/<int:saved_destination_id>",
    tags=[saved_tag],
    summary="Delete a saved destination",
    responses={204: None, 404: ErrorResponse, 422: ErrorResponse},
)
def remove_saved_destination(path: SavedDestinationPath):
    delete_saved_destination(path.saved_destination_id)
    return "", 204
