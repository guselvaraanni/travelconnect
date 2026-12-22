"""Destination search, summary, and stored destination endpoints."""

from __future__ import annotations

from flask_openapi3 import APIBlueprint, Tag
from pydantic import BaseModel, Field, model_validator

from app.schemas.response_schema import (
    DestinationSearchResponse,
    DestinationSummaryResponse,
    ErrorResponse,
)
from app.schemas.geocoding_schema import GeoLocation
from app.services.aggregation_service import build_destination_summary
from app.services.destination_service import (
    DEFAULT_SEARCH_COUNT,
    MAX_SEARCH_COUNT,
    get_stored_destination,
    search_destinations,
)
from app.services.weather_service import DEFAULT_FORECAST_DAYS, MAX_FORECAST_DAYS

destination_tag = Tag(
    name="destinations",
    description="Search destinations and return a unified travel summary",
)
destination_bp = APIBlueprint(
    "destinations",
    __name__,
    url_prefix="/api/v1",
    abp_tags=[destination_tag],
)


class DestinationSearchQuery(BaseModel):
    city: str = Field(
        min_length=2,
        max_length=100,
        description="City name to search, at least 2 characters",
    )
    count: int = Field(
        default=DEFAULT_SEARCH_COUNT,
        ge=1,
        le=MAX_SEARCH_COUNT,
        description="Maximum number of matches to return",
    )


class DestinationSummaryQuery(BaseModel):
    city: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
        description="City name to summarize. Provide city or destination_id.",
    )
    destination_id: int | None = Field(
        default=None,
        ge=1,
        description="Stored destination id. Provide city or destination_id.",
    )
    forecast_days: int = Field(
        default=DEFAULT_FORECAST_DAYS,
        ge=1,
        le=MAX_FORECAST_DAYS,
        description="Number of forecast days to include, from 1 to 7",
    )

    @model_validator(mode="after")
    def require_exactly_one_lookup_key(self):
        has_city = self.city is not None and self.city.strip() != ""
        has_id = self.destination_id is not None
        if has_city == has_id:
            raise ValueError("Provide exactly one of city or destination_id.")
        return self


class DestinationPath(BaseModel):
    destination_id: int = Field(ge=1, description="Stored destination id")


@destination_bp.get(
    "/destinations/search",
    tags=[destination_tag],
    summary="Search destinations by city name",
    description=(
        "Looks up matching places with Open-Meteo Geocoding, stores them, "
        "and returns normalized locations sorted by population, largest first."
    ),
    responses={
        200: DestinationSearchResponse,
        404: ErrorResponse,
        422: ErrorResponse,
        503: ErrorResponse,
    },
)
def search_destinations_route(query: DestinationSearchQuery):
    matches = search_destinations(query.city, count=query.count)
    payload = DestinationSearchResponse(
        query=query.city.strip(),
        count=len(matches),
        items=matches,
    )
    return payload.model_dump(exclude_none=True), 200


@destination_bp.get(
    "/destinations/summary",
    tags=[destination_tag],
    summary="Get a unified destination summary",
    description=(
        "Resolves a city or a stored destination id, then combines geography, "
        "country information, and weather into one response. If weather or "
        "country lookup fails, the response is still HTTP 200 and that section is empty."
    ),
    responses={
        200: DestinationSummaryResponse,
        404: ErrorResponse,
        422: ErrorResponse,
        503: ErrorResponse,
    },
)
def destination_summary_route(query: DestinationSummaryQuery):
    summary = build_destination_summary(
        query.city,
        destination_id=query.destination_id,
        forecast_days=query.forecast_days,
    )
    return summary.model_dump(exclude_none=True), 200


@destination_bp.get(
    "/destinations/<int:destination_id>",
    tags=[destination_tag],
    summary="Get a stored destination",
    description=(
        "Returns a destination previously saved by search or summary. "
        "This endpoint does not call weather or country providers."
    ),
    responses={200: GeoLocation, 404: ErrorResponse, 422: ErrorResponse},
)
def get_destination_route(path: DestinationPath):
    destination = get_stored_destination(path.destination_id)
    return destination.model_dump(exclude_none=True), 200
