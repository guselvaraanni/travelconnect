"""Combine geocoding, weather, and country data into one destination summary."""

from __future__ import annotations

from app.integrations.exceptions import ProviderError
from app.schemas.geocoding_schema import GeoLocation
from app.schemas.response_schema import DestinationSummaryResponse, ProviderStatus
from app.services.country_service import get_destination_country
from app.services.destination_service import (
    MAX_SEARCH_COUNT,
    DestinationNotFoundError,
    GeocodingUnavailableError,
    get_stored_destination,
    resolve_destinations,
)
from app.services.history_service import (
    STATUS_NOT_FOUND,
    STATUS_PROVIDER_ERROR,
    STATUS_SUCCESS,
    record_search,
)
from app.services.weather_service import DEFAULT_FORECAST_DAYS, get_destination_weather
from app.utils.exceptions import AppError
from app.utils.logger import get_logger

logger = get_logger("travelconnect.aggregation")


def build_destination_summary(
    city: str | None = None,
    *,
    destination_id: int | None = None,
    forecast_days: int = DEFAULT_FORECAST_DAYS,
) -> DestinationSummaryResponse:
    """Build a unified destination summary for a city name or stored id.

    Geocoding is required when looking up by city. Weather and country
    failures are recorded as partial results so the client still receives
    the destination it asked for.
    """
    if (city is None or city.strip() == "") == (destination_id is None):
        raise AppError(
            code="validation_error",
            message="Provide exactly one of city or destination_id.",
            status=422,
        )

    query_text, destination, geocoding_status = _resolve_summary_destination(
        city=city,
        destination_id=destination_id,
    )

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

    record_search(
        query_text=query_text,
        matched_count=1,
        status=STATUS_SUCCESS,
        selected_destination_id=destination.id,
    )

    return DestinationSummaryResponse(
        query=query_text,
        destination=destination,
        country=country,
        weather=weather,
        providers={
            "geocoding": ProviderStatus(status=geocoding_status),
            "weather": ProviderStatus(status=weather_status),
            "country": ProviderStatus(status=country_status),
        },
    )


def _resolve_summary_destination(
    *,
    city: str | None,
    destination_id: int | None,
) -> tuple[str, GeoLocation, str]:
    if destination_id is not None:
        destination = get_stored_destination(destination_id)
        return destination.name, destination, "ok"

    query = city.strip() if city else ""
    try:
        matches = resolve_destinations(query, count=MAX_SEARCH_COUNT)
    except DestinationNotFoundError:
        record_search(query_text=query, matched_count=0, status=STATUS_NOT_FOUND)
        raise
    except GeocodingUnavailableError:
        record_search(query_text=query, matched_count=0, status=STATUS_PROVIDER_ERROR)
        raise
    return query, matches[0], "ok"
