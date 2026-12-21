"""Mocked unit tests for the countries.dev provider."""

from __future__ import annotations

import pytest

from app.integrations import country_provider
from app.integrations.exceptions import (
    ProviderNotFoundError,
    ProviderResponseError,
)
from app.integrations.http_client import HttpClient


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_get_country_by_code_normalizes_response(app_ctx):
    payload = {
        "name": "India",
        "alpha2Code": "IN",
        "capital": "New Delhi",
        "region": "Asia",
        "currencies": [
            {"code": "INR", "name": "Indian rupee", "symbol": "₹"},
        ],
        "languages": [
            {"name": "Hindi", "iso639_1": "hi"},
            {"name": "English", "iso639_1": "en"},
        ],
    }

    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            assert url.endswith("/alpha/IN")
            return payload

    country = country_provider.get_country_by_code(
        "in",
        http_client=FakeClient(),
    )

    assert country.name == "India"
    assert country.country_code == "IN"
    assert country.capital == "New Delhi"
    assert country.region == "Asia"
    assert country.currencies[0].code == "INR"
    assert country.languages == ["Hindi", "English"]
    assert country.source == "countries.dev"


def test_get_country_by_code_raises_not_found(app_ctx):
    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            raise ProviderNotFoundError(provider, "Resource not found")

    with pytest.raises(ProviderNotFoundError):
        country_provider.get_country_by_code("ZZ", http_client=FakeClient())


def test_get_country_by_code_rejects_invalid_code(app_ctx):
    with pytest.raises(ProviderResponseError):
        country_provider.get_country_by_code("IND")
