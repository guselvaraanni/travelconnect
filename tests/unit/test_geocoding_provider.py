"""Mocked unit tests for the Open-Meteo geocoding provider."""

from __future__ import annotations

import pytest

from app.integrations import geocoding_provider
from app.integrations.exceptions import ProviderResponseError
from app.integrations.http_client import HttpClient


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_search_locations_normalizes_results(app_ctx, monkeypatch):
    payload = {
        "results": [
            {
                "id": 1264527,
                "name": "Chennai",
                "latitude": 13.08784,
                "longitude": 80.27847,
                "elevation": 14.0,
                "timezone": "Asia/Kolkata",
                "country_code": "IN",
                "country": "India",
                "admin1": "Tamil Nadu",
                "population": 4681087,
            }
        ]
    }

    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            assert url.endswith("/v1/search")
            assert params["name"] == "Chennai"
            assert params["count"] == 5
            assert params["format"] == "json"
            return payload

    results = geocoding_provider.search_locations(
        "Chennai",
        http_client=FakeClient(),
    )

    assert len(results) == 1
    place = results[0]
    assert place.provider_location_id == 1264527
    assert place.name == "Chennai"
    assert place.latitude == 13.08784
    assert place.country_code == "IN"
    assert place.country_name == "India"
    assert place.source == "Open-Meteo Geocoding"


def test_search_locations_returns_empty_list_when_provider_has_no_results(
    app_ctx, monkeypatch
):
    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            # Real Open-Meteo behaviour for unknown cities.
            return {"generationtime_ms": 0.2}

    results = geocoding_provider.search_locations(
        "NotARealCityXYZ",
        http_client=FakeClient(),
    )
    assert results == []


def test_search_locations_rejects_single_character_without_http_call(app_ctx):
    class BoomClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, *args, **kwargs):
            raise AssertionError("HTTP should not be called for short names")

    assert geocoding_provider.search_locations("A", http_client=BoomClient()) == []


def test_search_locations_raises_on_invalid_payload(app_ctx):
    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            return {"results": [{"id": "bad", "name": 123}]}

    with pytest.raises(ProviderResponseError):
        geocoding_provider.search_locations("Chennai", http_client=FakeClient())
