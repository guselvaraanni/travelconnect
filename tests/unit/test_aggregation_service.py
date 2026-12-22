"""Unit tests for destination summary aggregation."""

from __future__ import annotations

import pytest

from app.integrations.exceptions import ProviderUnavailableError
from app.schemas.country_schema import CountryInfo
from app.schemas.geocoding_schema import GeoLocation
from app.schemas.weather_schema import CurrentWeather, WeatherInfo
from app.services import aggregation_service


def _chennai() -> GeoLocation:
    return GeoLocation(
        provider_location_id=1264527,
        name="Chennai",
        latitude=13.08784,
        longitude=80.27847,
        country_code="IN",
        country_name="India",
        admin1="Tamil Nadu",
        population=4681087,
    )


def _weather() -> WeatherInfo:
    return WeatherInfo(
        timezone="Asia/Kolkata",
        current=CurrentWeather(
            time="2026-12-21T12:15",
            temperature_c=29.3,
            relative_humidity_percent=58,
            weather_code=1,
            weather_description="Mainly clear",
            wind_speed_kmh=12.2,
        ),
        forecast=[],
    )


def _india() -> CountryInfo:
    return CountryInfo(
        name="India",
        country_code="IN",
        capital="New Delhi",
        region="Asia",
        currencies=[],
        languages=["Hindi", "English"],
    )


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_summary_combines_all_providers(app_ctx, monkeypatch):
    monkeypatch.setattr(
        aggregation_service,
        "resolve_destinations",
        lambda city, count=10: [_chennai()],
    )
    monkeypatch.setattr(
        aggregation_service,
        "get_destination_weather",
        lambda lat, lon, forecast_days=3: _weather(),
    )
    monkeypatch.setattr(
        aggregation_service,
        "get_destination_country",
        lambda code: _india(),
    )

    summary = aggregation_service.build_destination_summary("Chennai")

    assert summary.destination.name == "Chennai"
    assert summary.weather is not None
    assert summary.weather.current.temperature_c == 29.3
    assert summary.country is not None
    assert summary.country.capital == "New Delhi"
    assert summary.providers["geocoding"].status == "ok"
    assert summary.providers["weather"].status == "ok"
    assert summary.providers["country"].status == "ok"


def test_summary_keeps_destination_when_weather_fails(app_ctx, monkeypatch):
    monkeypatch.setattr(
        aggregation_service,
        "resolve_destinations",
        lambda city, count=10: [_chennai()],
    )

    def weather_down(lat, lon, forecast_days=3):
        raise ProviderUnavailableError("open-meteo-weather", "down")

    monkeypatch.setattr(aggregation_service, "get_destination_weather", weather_down)
    monkeypatch.setattr(
        aggregation_service,
        "get_destination_country",
        lambda code: _india(),
    )

    summary = aggregation_service.build_destination_summary("Chennai")

    assert summary.destination.name == "Chennai"
    assert summary.weather is None
    assert summary.country is not None
    assert summary.providers["weather"].status == "unavailable"
    assert summary.providers["country"].status == "ok"


def test_summary_keeps_destination_when_country_fails(app_ctx, monkeypatch):
    monkeypatch.setattr(
        aggregation_service,
        "resolve_destinations",
        lambda city, count=10: [_chennai()],
    )
    monkeypatch.setattr(
        aggregation_service,
        "get_destination_weather",
        lambda lat, lon, forecast_days=3: _weather(),
    )

    def country_down(code):
        raise ProviderUnavailableError("countries.dev", "down")

    monkeypatch.setattr(aggregation_service, "get_destination_country", country_down)

    summary = aggregation_service.build_destination_summary("Chennai")

    assert summary.weather is not None
    assert summary.country is None
    assert summary.providers["country"].status == "unavailable"
    assert summary.providers["weather"].status == "ok"
