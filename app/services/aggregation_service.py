"""Combine geocoding, weather, and country data into one destination summary."""

from __future__ import annotations

from app.integrations.exceptions import ProviderError
from app.schemas.response_schema import DestinationSummaryResponse, ProviderStatus
from app.services.country_service import get_destination_country
from app.services.destination_service import MAX_SEARCH_COUNT, search_destinations
from app.services.weather_service import DEFAULT_FORECAST_DAYS, get_destination_weather
from app.utils.logger import get_logger

logger = get_logger("travelconnect.aggregation")


def build_destination_summary(
    city: str,
    *,
    forecast_days: int = DEFAULT_FORECAST_DAYS,
) -> DestinationSummaryResponse:
    """Build a unified destination summary for a city name.

    Geocoding is required. Weather and country failures are recorded as
    partial results so the client still receives the destination it asked for.
    """
    # One geocoding call. Search uses a wider candidate set so the largest
    # matching city wins when several places share a name.
    matches = search_destinations(city, count=MAX_SEARCH_COUNT)
    destination = matches[0]
    query = city.strip()

    weather = None
    country = None
    weather_status = "unavailable"
    country_status = "unavailable"

    try:
        weather = get_destination_weather(
            destination.latitude,
            destination.longitude,
            forecast_days=forecast_days,
        )
        weather_status = "ok"
    except ProviderError as exc:
        logger.warning(
            "summary weather unavailable provider=%s reason=%s",
            exc.provider,
            exc.message,
        )

    if destination.country_code:
        try:
            country = get_destination_country(destination.country_code)
            country_status = "ok"
        except ProviderError as exc:
            logger.warning(
                "summary country unavailable provider=%s reason=%s",
                exc.provider,
                exc.message,
            )
    else:
        logger.warning(
            "summary country skipped destination=%s reason=missing_country_code",
            destination.provider_location_id,
        )

    return DestinationSummaryResponse(
        query=query,
        destination=destination,
        country=country,
        weather=weather,
        providers={
            "geocoding": ProviderStatus(status="ok"),
            "weather": ProviderStatus(status=weather_status),
            "country": ProviderStatus(status=country_status),
        },
    )
