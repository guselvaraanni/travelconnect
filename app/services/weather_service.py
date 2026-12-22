"""Weather lookup business rules."""

from __future__ import annotations

from app.integrations.weather_provider import get_weather
from app.schemas.weather_schema import WeatherInfo

DEFAULT_FORECAST_DAYS = 3
MAX_FORECAST_DAYS = 7


def get_destination_weather(
    latitude: float,
    longitude: float,
    *,
    forecast_days: int = DEFAULT_FORECAST_DAYS,
) -> WeatherInfo:
    """Return current weather and a short forecast for one destination."""
    safe_days = max(1, min(forecast_days, MAX_FORECAST_DAYS))
    return get_weather(latitude, longitude, forecast_days=safe_days)
