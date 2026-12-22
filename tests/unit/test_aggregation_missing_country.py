"""Aggregation behaviour when a destination has no country code."""

from __future__ import annotations

import pytest

from app.schemas.geocoding_schema import GeoLocation
from app.schemas.weather_schema import CurrentWeather, WeatherInfo
from app.services import aggregation_service


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_summary_marks_country_unavailable_without_country_code(app_ctx, monkeypatch):
    place = GeoLocation(
        provider_location_id=99,
        name="Unknown Isle",
        latitude=0.0,
        longitude=0.0,
        country_code=None,
    )
    weather = WeatherInfo(
        timezone="UTC",
        current=CurrentWeather(
            time="2026-12-22T00:00",
            temperature_c=20.0,
            weather_code=0,
            weather_description="Clear sky",
        ),
        forecast=[],
    )

    monkeypatch.setattr(
        aggregation_service,
        "resolve_destinations",
        lambda city, count=10: [place],
    )
    monkeypatch.setattr(
        aggregation_service,
        "get_destination_weather",
        lambda lat, lon, forecast_days=3: weather,
    )

    def country_should_not_run(code):
        raise AssertionError("country lookup should be skipped")

    monkeypatch.setattr(
        aggregation_service,
        "get_destination_country",
        country_should_not_run,
    )

    summary = aggregation_service.build_destination_summary("Unknown Isle")

    assert summary.country is None
    assert summary.providers["country"].status == "unavailable"
    assert summary.providers["weather"].status == "ok"
