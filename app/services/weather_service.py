"""Weather lookup business rules."""

from __future__ import annotations

from flask import current_app

from app.integrations.weather_provider import get_weather
from app.schemas.weather_schema import WeatherInfo
from app.services.cache_service import get_cached, set_cached

DEFAULT_FORECAST_DAYS = 3
MAX_FORECAST_DAYS = 7


def get_destination_weather(
    latitude: float,
    longitude: float,
    *,
    forecast_days: int = DEFAULT_FORECAST_DAYS,
) -> WeatherInfo:
    """Return current weather and a short forecast for one destination.

    Coordinates are rounded to two decimal places in the cache key so tiny
    floating-point differences do not create duplicate weather entries.
    """
    safe_days = max(1, min(forecast_days, MAX_FORECAST_DAYS))
    cache_key = (
        f"weather:{round(latitude, 2):.2f}:{round(longitude, 2):.2f}:{safe_days}"
    )
    cached = get_cached(cache_key)
    if cached is not None:
        return WeatherInfo.model_validate(cached)

    weather = get_weather(latitude, longitude, forecast_days=safe_days)
    set_cached(
        cache_key,
        weather.model_dump(),
        provider="open-meteo-weather",
        ttl_seconds=int(current_app.config["CACHE_TTL_WEATHER_SECONDS"]),
    )
    return weather
