"""Destination search business rules."""

from __future__ import annotations

from app.integrations.exceptions import ProviderError
from app.integrations.geocoding_provider import search_locations
from app.schemas.geocoding_schema import GeoLocation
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


def search_destinations(city: str, *, count: int = DEFAULT_SEARCH_COUNT) -> list[GeoLocation]:
    """Search destinations by city name.

    Results are sorted by population, largest first, so ambiguous names
    such as Paris prefer the better-known match.
    """
    query = normalize_city(city)
    safe_count = max(1, min(count, MAX_SEARCH_COUNT))

    try:
        matches = search_locations(query, count=safe_count)
    except ProviderError as exc:
        logger.warning(
            "geocoding failed provider=%s reason=%s",
            exc.provider,
            exc.message,
        )
        raise GeocodingUnavailableError() from exc

    if not matches:
        raise DestinationNotFoundError(query)

    ranked = sorted(
        matches,
        key=lambda item: item.population or 0,
        reverse=True,
    )
    logger.info("destination search query_len=%s matches=%s", len(query), len(ranked))
    return ranked
