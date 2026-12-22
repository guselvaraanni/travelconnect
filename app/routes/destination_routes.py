"""Destination search and summary endpoints."""

from __future__ import annotations

from flask_openapi3 import APIBlueprint, Tag
from pydantic import BaseModel, Field

from app.schemas.response_schema import (
    DestinationSearchResponse,
    DestinationSummaryResponse,
    ErrorResponse,
)
from app.services.aggregation_service import build_destination_summary
from app.services.destination_service import (
    DEFAULT_SEARCH_COUNT,
    MAX_SEARCH_COUNT,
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
    city: str = Field(
        min_length=2,
        max_length=100,
        description="City name to summarize, at least 2 characters",
    )
    forecast_days: int = Field(
        default=DEFAULT_FORECAST_DAYS,
        ge=1,
        le=MAX_FORECAST_DAYS,
        description="Number of forecast days to include, from 1 to 7",
    )


@destination_bp.get(
    "/destinations/search",
    tags=[destination_tag],
    summary="Search destinations by city name",
    description=(
        "Looks up matching places with Open-Meteo Geocoding and returns "
        "normalized locations sorted by population, largest first."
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
        "Resolves the city, then combines geography, country information, "
        "and weather into one response. If weather or country lookup fails, "
        "the response is still HTTP 200 and that section is empty."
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
        forecast_days=query.forecast_days,
    )
    return summary.model_dump(exclude_none=True), 200
