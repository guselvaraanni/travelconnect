"""Unit tests for caching and skipped provider calls."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models.destination import utc_now
from app.models.external_cache import ExternalCache
from app.schemas.country_schema import CountryInfo
from app.schemas.geocoding_schema import GeoLocation
from app.schemas.weather_schema import CurrentWeather, WeatherInfo
from app.services.cache_service import get_cached, set_cached
from app.services.country_service import get_destination_country
from app.services.destination_service import resolve_destinations
from app.services.weather_service import get_destination_weather


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def _chennai() -> GeoLocation:
    return GeoLocation(
        provider_location_id=1264527,
        name="Chennai",
        latitude=13.08784,
        longitude=80.27847,
        country_code="IN",
        country_name="India",
        population=4681087,
    )


def _weather() -> WeatherInfo:
    return WeatherInfo(
        timezone="Asia/Kolkata",
        current=CurrentWeather(
            time="2026-12-22T10:00",
            temperature_c=27.6,
            weather_code=2,
            weather_description="Partly cloudy",
        ),
        forecast=[],
    )


def test_expired_cache_is_treated_as_miss(app_ctx):
    set_cached("demo:key", {"ok": True}, provider="demo", ttl_seconds=60)
    row = db.session.scalar(select(ExternalCache).where(ExternalCache.cache_key == "demo:key"))
    row.expires_at = utc_now() - timedelta(seconds=1)
    db.session.commit()

    assert get_cached("demo:key") is None


def test_geocoding_cache_skips_second_provider_call(app_ctx, monkeypatch):
    from app.services import destination_service

    calls = {"count": 0}

    def fake_search(name, count=5):
        calls["count"] += 1
        return [_chennai()]

    monkeypatch.setattr(destination_service, "search_locations", fake_search)

    first = resolve_destinations("Chennai", count=5)
    second = resolve_destinations("chennai", count=5)

    assert first[0].name == "Chennai"
    assert second[0].provider_location_id == 1264527
    assert calls["count"] == 1


def test_weather_cache_uses_rounded_coordinates(app_ctx, monkeypatch):
    from app.services import weather_service

    calls = {"count": 0}

    def fake_weather(latitude, longitude, forecast_days=3):
        calls["count"] += 1
        return _weather()

    monkeypatch.setattr(weather_service, "get_weather", fake_weather)

    first = get_destination_weather(13.08784, 80.27847, forecast_days=3)
    second = get_destination_weather(13.087841, 80.278471, forecast_days=3)

    assert first.current.temperature_c == 27.6
    assert second.current.weather_description == "Partly cloudy"
    assert calls["count"] == 1


def test_country_cache_skips_second_provider_call(app_ctx, monkeypatch):
    from app.services import country_service

    calls = {"count": 0}

    def fake_country(code):
        calls["count"] += 1
        return CountryInfo(
            name="India",
            country_code="IN",
            capital="New Delhi",
            region="Asia",
            languages=["Hindi", "English"],
        )

    monkeypatch.setattr(country_service, "get_country_by_code", fake_country)

    first = get_destination_country("in")
    second = get_destination_country("IN")

    assert first.capital == "New Delhi"
    assert second.country_code == "IN"
    assert calls["count"] == 1
