"""Country lookup business rules."""

from __future__ import annotations

from app.integrations.country_provider import get_country_by_code
from app.schemas.country_schema import CountryInfo


def get_destination_country(country_code: str) -> CountryInfo:
    """Return normalized country information for an ISO alpha-2 code."""
    return get_country_by_code(country_code)
