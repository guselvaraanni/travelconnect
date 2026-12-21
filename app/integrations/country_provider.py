"""countries.dev country data client.

We use countries.dev because REST Countries v3.1 now returns a
deprecation error, and REST Countries v5 requires an API key.

Docs: https://countries.dev/docs
Endpoint: GET {COUNTRY_BASE_URL}/alpha/{iso2}
"""

from __future__ import annotations

from flask import current_app
from pydantic import ValidationError

from app.integrations.exceptions import (
    ProviderNotFoundError,
    ProviderResponseError,
)
from app.integrations.http_client import HttpClient, get_http_client
from app.schemas.country_schema import (
    CountriesDevCountry,
    CountryInfo,
    CurrencyInfo,
)
from app.utils.logger import get_logger

logger = get_logger("travelconnect.country")

PROVIDER_NAME = "countries.dev"


def get_country_by_code(
    country_code: str,
    *,
    http_client: HttpClient | None = None,
) -> CountryInfo:
    """Fetch normalized country details by ISO 3166-1 alpha-2 code."""
    code = country_code.strip().upper()
    if len(code) != 2 or not code.isalpha():
        raise ProviderResponseError(
            PROVIDER_NAME,
            "country_code must be a 2-letter ISO alpha-2 value",
        )

    client = http_client or get_http_client()
    base_url = current_app.config["COUNTRY_BASE_URL"].rstrip("/")
    url = f"{base_url}/alpha/{code}"

    try:
        payload = client.get_json(url, provider=PROVIDER_NAME)
    except ProviderNotFoundError:
        # Re-raise with a clearer destination-oriented message.
        raise ProviderNotFoundError(
            PROVIDER_NAME,
            f"No country found for code {code}",
        ) from None

    try:
        parsed = CountriesDevCountry.model_validate(payload)
    except ValidationError as exc:
        logger.warning("provider=%s reason=invalid_response", PROVIDER_NAME)
        raise ProviderResponseError(
            PROVIDER_NAME,
            "Country response failed validation",
        ) from exc

    country = _to_country_info(parsed)
    logger.info(
        "provider=%s operation=lookup country_code=%s",
        PROVIDER_NAME,
        country.country_code,
    )
    return country


def _to_country_info(parsed: CountriesDevCountry) -> CountryInfo:
    return CountryInfo(
        name=parsed.name,
        country_code=parsed.alpha2Code.upper(),
        capital=parsed.capital,
        region=parsed.region,
        currencies=[
            CurrencyInfo(code=item.code, name=item.name, symbol=item.symbol)
            for item in parsed.currencies
        ],
        languages=[item.name for item in parsed.languages if item.name],
    )
