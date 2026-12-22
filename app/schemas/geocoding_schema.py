"""Schemas for Open-Meteo Geocoding responses and our normalized locations."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OpenMeteoGeoResult(BaseModel):
    """One location object as returned by Open-Meteo Geocoding."""

    model_config = ConfigDict(extra="ignore")

    id: int
    name: str
    latitude: float
    longitude: float
    elevation: float | None = None
    timezone: str | None = None
    country_code: str | None = None
    country: str | None = None
    admin1: str | None = None
    population: int | None = None


class OpenMeteoGeocodingResponse(BaseModel):
    """Top-level geocoding payload.

    Unknown cities may omit the results key entirely.
    """

    model_config = ConfigDict(extra="ignore")

    results: list[OpenMeteoGeoResult] = Field(default_factory=list)


class GeoLocation(BaseModel):
    """Normalized location used inside TravelConnect."""

    id: int | None = None
    provider_location_id: int
    name: str
    latitude: float
    longitude: float
    elevation_m: float | None = None
    timezone: str | None = None
    country_code: str | None = None
    country_name: str | None = None
    admin1: str | None = None
    population: int | None = None
    source: str = "Open-Meteo Geocoding"
