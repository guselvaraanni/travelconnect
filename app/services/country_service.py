"""Country lookup business rules."""

from __future__ import annotations

from flask import current_app

from app.integrations.country_provider import get_country_by_code
from app.schemas.country_schema import CountryInfo
from app.services.cache_service import get_cached, set_cached


def get_destination_country(country_code: str) -> CountryInfo:
    """Return normalized country information for an ISO alpha-2 code."""
    code = country_code.strip().upper()
    cache_key = f"country:{code}"
    cached = get_cached(cache_key)
    if cached is not None:
        return CountryInfo.model_validate(cached)

    country = get_country_by_code(code)
    set_cached(
        cache_key,
        country.model_dump(),
        provider="countries.dev",
        ttl_seconds=int(current_app.config["CACHE_TTL_COUNTRY_SECONDS"]),
    )
    return country
