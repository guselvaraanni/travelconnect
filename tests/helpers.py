"""Shared fake provider payloads for tests."""

from __future__ import annotations

from app.schemas.country_schema import CountryInfo
from app.schemas.geocoding_schema import GeoLocation
from app.schemas.weather_schema import CurrentWeather, DailyForecast, WeatherInfo


def chennai_location() -> GeoLocation:
    return GeoLocation(
        provider_location_id=1264527,
        name="Chennai",
        latitude=13.08784,
        longitude=80.27847,
        elevation_m=14.0,
        timezone="Asia/Kolkata",
        country_code="IN",
        country_name="India",
        admin1="Tamil Nadu",
        population=4681087,
    )


def chennai_weather() -> WeatherInfo:
    return WeatherInfo(
        timezone="Asia/Kolkata",
        current=CurrentWeather(
            time="2026-12-22T16:30",
            temperature_c=27.7,
            relative_humidity_percent=57,
            weather_code=1,
            weather_description="Mainly clear",
            wind_speed_kmh=12.9,
        ),
        forecast=[
            DailyForecast(
                date="2026-12-22",
                weather_code=3,
                weather_description="Overcast",
                temperature_max_c=28.9,
                temperature_min_c=24.3,
                precipitation_sum_mm=0.0,
            )
        ],
    )


def india_country() -> CountryInfo:
    return CountryInfo(
        name="India",
        country_code="IN",
        capital="New Delhi",
        region="Asia",
        currencies=[],
        languages=["Hindi", "English"],
    )


def stub_providers(monkeypatch, *, geocode_results=None, weather=None, country=None):
    """Replace outbound provider calls with in-memory fakes."""
    from app.services import country_service, destination_service, weather_service

    calls = {"geocode": 0, "weather": 0, "country": 0}
    results = [chennai_location()] if geocode_results is None else geocode_results

    def fake_search(name, count=5):
        calls["geocode"] += 1
        return list(results)

    def fake_weather(latitude, longitude, forecast_days=3):
        calls["weather"] += 1
        return weather if weather is not None else chennai_weather()

    def fake_country(code):
        calls["country"] += 1
        return country if country is not None else india_country()

    monkeypatch.setattr(destination_service, "search_locations", fake_search)
    monkeypatch.setattr(weather_service, "get_weather", fake_weather)
    monkeypatch.setattr(country_service, "get_country_by_code", fake_country)
    return calls
