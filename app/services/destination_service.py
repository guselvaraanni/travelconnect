"""Destination search, persistence, and lookup business rules."""

from __future__ import annotations

from flask import current_app
from sqlalchemy import select

from app.extensions import db
from app.integrations.exceptions import ProviderError
from app.integrations.geocoding_provider import search_locations
from app.models.destination import Destination, utc_now
from app.schemas.geocoding_schema import GeoLocation
from app.services.cache_service import get_cached, set_cached
from app.services.history_service import (
    STATUS_NOT_FOUND,
    STATUS_PROVIDER_ERROR,
    STATUS_SUCCESS,
    record_search,
)
from app.utils.exceptions import AppError
from app.utils.logger import get_logger

logger = get_logger("travelconnect.destination_service")

MIN_CITY_LENGTH = 2
MAX_CITY_LENGTH = 100
DEFAULT_SEARCH_COUNT = 5
MAX_SEARCH_COUNT = 10


class DestinationNotFoundError(AppError):
    def __init__(self, city: str) -> None:
        super().__init__(
            code="destination_not_found",
            message=f"No destination found for '{city}'.",
            status=404,
        )


class StoredDestinationNotFoundError(AppError):
    def __init__(self, destination_id: int) -> None:
        super().__init__(
            code="destination_not_found",
            message=f"Destination {destination_id} was not found.",
            status=404,
        )


class GeocodingUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="geocoding_unavailable",
            message="Destination lookup is temporarily unavailable.",
            status=503,
        )


def normalize_city(city: str) -> str:
    """Trim whitespace and reject names that cannot be searched."""
    cleaned = city.strip()
    if len(cleaned) < MIN_CITY_LENGTH:
        raise AppError(
            code="validation_error",
            message="city must be at least 2 characters.",
            status=422,
        )
    if len(cleaned) > MAX_CITY_LENGTH:
        raise AppError(
            code="validation_error",
            message="city must be at most 100 characters.",
            status=422,
        )
    return cleaned


def to_geo_location(destination: Destination) -> GeoLocation:
    """Convert a stored destination into the public location schema."""
    return GeoLocation(
        id=destination.id,
        provider_location_id=destination.provider_location_id,
        name=destination.name,
        latitude=destination.latitude,
        longitude=destination.longitude,
        elevation_m=destination.elevation_m,
        timezone=destination.timezone,
        country_code=destination.country_code,
        country_name=destination.country_name,
        admin1=destination.admin1,
        population=destination.population,
    )


def upsert_destination(location: GeoLocation) -> Destination:
    """Insert or refresh a destination using the provider location id."""
    destination = db.session.scalar(
        select(Destination).where(
            Destination.provider_location_id == location.provider_location_id
        )
    )
    if destination is None:
        destination = Destination(provider_location_id=location.provider_location_id)
        db.session.add(destination)

    destination.name = location.name
    destination.admin1 = location.admin1
    destination.country_code = location.country_code
    destination.country_name = location.country_name
    destination.latitude = location.latitude
    destination.longitude = location.longitude
    destination.timezone = location.timezone
    destination.elevation_m = location.elevation_m
    destination.population = location.population
    destination.updated_at = utc_now()
    db.session.flush()
    return destination


def persist_locations(locations: list[GeoLocation]) -> list[GeoLocation]:
    """Store geocoding matches and return them with TravelConnect ids."""
    stored = [to_geo_location(upsert_destination(item)) for item in locations]
    db.session.commit()
    return stored


def get_destination_or_404(destination_id: int) -> Destination:
    destination = db.session.get(Destination, destination_id)
    if destination is None:
        raise StoredDestinationNotFoundError(destination_id)
    return destination


def get_stored_destination(destination_id: int) -> GeoLocation:
    """Return a previously stored destination without calling external APIs."""
    return to_geo_location(get_destination_or_404(destination_id))


def resolve_destinations(city: str, *, count: int = DEFAULT_SEARCH_COUNT) -> list[GeoLocation]:
    """Geocode a city and persist the matches. Does not write search history."""
    query = normalize_city(city)
    safe_count = max(1, min(count, MAX_SEARCH_COUNT))

    cache_key = f"geocode:{query.lower()}:{safe_count}"
    cached = get_cached(cache_key)
    if cached is not None:
        matches = [GeoLocation.model_validate(item) for item in cached]
    else:
        try:
            matches = search_locations(query, count=safe_count)
        except ProviderError as exc:
            logger.warning(
                "geocoding failed provider=%s reason=%s",
                exc.provider,
                exc.message,
            )
            raise GeocodingUnavailableError() from exc
        set_cached(
            cache_key,
            [item.model_dump() for item in matches],
            provider="open-meteo-geocoding",
            ttl_seconds=int(current_app.config["CACHE_TTL_GEOCODING_SECONDS"]),
        )

    if not matches:
        raise DestinationNotFoundError(query)

    ranked = sorted(
        matches,
        key=lambda item: item.population or 0,
        reverse=True,
    )
    stored = persist_locations(ranked)
    logger.info("destination search query_len=%s matches=%s", len(query), len(stored))
    return stored


def search_destinations(city: str, *, count: int = DEFAULT_SEARCH_COUNT) -> list[GeoLocation]:
    """Search destinations by city name and record the lookup."""
    query = city.strip()
    try:
        matches = resolve_destinations(city, count=count)
    except DestinationNotFoundError:
        record_search(
            query_text=query,
            matched_count=0,
            status=STATUS_NOT_FOUND,
        )
        raise
    except GeocodingUnavailableError:
        record_search(
            query_text=query,
            matched_count=0,
            status=STATUS_PROVIDER_ERROR,
        )
        raise

    record_search(
        query_text=query,
        matched_count=len(matches),
        status=STATUS_SUCCESS,
        selected_destination_id=matches[0].id,
    )
    return matches
