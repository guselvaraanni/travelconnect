"""Open-Meteo Geocoding API client.

Docs: https://open-meteo.com/en/docs/geocoding-api
Endpoint: GET {GEOCODING_BASE_URL}/v1/search
"""

from __future__ import annotations

from flask import current_app
from pydantic import ValidationError

from app.integrations.exceptions import ProviderResponseError
from app.integrations.http_client import HttpClient, get_http_client
from app.schemas.geocoding_schema import (
    GeoLocation,
    OpenMeteoGeocodingResponse,
)
from app.utils.logger import get_logger

logger = get_logger("travelconnect.geocoding")

PROVIDER_NAME = "open-meteo-geocoding"


def search_locations(
    name: str,
    *,
    count: int = 5,
    language: str = "en",
    http_client: HttpClient | None = None,
) -> list[GeoLocation]:
    """Search locations by city name or postal code.

    Returns an empty list when the provider finds no matches.
    Open-Meteo returns HTTP 200 with no `results` key for unknown names.
    """
    cleaned = name.strip()
    if len(cleaned) < 2:
        # Open-Meteo docs: empty and single-character searches return no results.
        return []

    # Provider docs allow up to 100; we keep a conservative local cap.
    safe_count = max(1, min(count, 10))
    client = http_client or get_http_client()
    base_url = current_app.config["GEOCODING_BASE_URL"].rstrip("/")
    url = f"{base_url}/v1/search"

    payload = client.get_json(
        url,
        provider=PROVIDER_NAME,
        params={
            "name": cleaned,
            "count": safe_count,
            "language": language,
            "format": "json",
        },
    )

    try:
        parsed = OpenMeteoGeocodingResponse.model_validate(payload)
    except ValidationError as exc:
        logger.warning("provider=%s reason=invalid_response", PROVIDER_NAME)
        raise ProviderResponseError(
            PROVIDER_NAME,
            "Geocoding response failed validation",
        ) from exc

    locations = [_to_geo_location(item) for item in parsed.results]
    logger.info(
        "provider=%s operation=search query_len=%s result_count=%s",
        PROVIDER_NAME,
        len(cleaned),
        len(locations),
    )
    return locations


def _to_geo_location(item) -> GeoLocation:
    return GeoLocation(
        provider_location_id=item.id,
        name=item.name,
        latitude=item.latitude,
        longitude=item.longitude,
        elevation_m=item.elevation,
        timezone=item.timezone,
        country_code=item.country_code,
        country_name=item.country,
        admin1=item.admin1,
        population=item.population,
    )
