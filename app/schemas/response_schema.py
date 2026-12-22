"""Public API response and error schemas for destination endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field

from datetime import datetime

from app.schemas.country_schema import CountryInfo
from app.schemas.geocoding_schema import GeoLocation
from app.schemas.weather_schema import WeatherInfo


class ErrorDetail(BaseModel):
    loc: list[str | int] = Field(default_factory=list)
    msg: str
    type: str | None = None


class ErrorBody(BaseModel):
    code: str
    message: str
    status: int
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody


class DestinationSearchResponse(BaseModel):
    query: str
    count: int
    items: list[GeoLocation]


class ProviderStatus(BaseModel):
    status: str = Field(description="ok or unavailable")


class DestinationSummaryResponse(BaseModel):
    query: str
    destination: GeoLocation
    country: CountryInfo | None = None
    weather: WeatherInfo | None = None
    providers: dict[str, ProviderStatus]


class SavedDestinationResponse(BaseModel):
    id: int
    destination_id: int
    note: str | None = None
    created_at: datetime
    destination: GeoLocation


class SavedDestinationListResponse(BaseModel):
    items: list[SavedDestinationResponse]
    count: int


class SearchHistoryItem(BaseModel):
    id: int
    query_text: str
    matched_count: int
    selected_destination_id: int | None = None
    status: str
    created_at: datetime


class SearchHistoryListResponse(BaseModel):
    items: list[SearchHistoryItem]
    count: int
