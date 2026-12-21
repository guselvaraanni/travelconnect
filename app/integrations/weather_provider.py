"""Open-Meteo Forecast API client.

Docs: https://open-meteo.com/en/docs
Endpoint: GET {WEATHER_BASE_URL}/v1/forecast
"""

from __future__ import annotations

from flask import current_app
from pydantic import ValidationError

from app.integrations.exceptions import ProviderResponseError
from app.integrations.http_client import HttpClient, get_http_client
from app.integrations.wmo_codes import describe_weather_code
from app.schemas.weather_schema import (
    CurrentWeather,
    DailyForecast,
    OpenMeteoForecastResponse,
    WeatherInfo,
)
from app.utils.logger import get_logger

logger = get_logger("travelconnect.weather")

PROVIDER_NAME = "open-meteo-weather"

CURRENT_FIELDS = "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
DAILY_FIELDS = (
    "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum"
)


def get_weather(
    latitude: float,
    longitude: float,
    *,
    forecast_days: int = 3,
    http_client: HttpClient | None = None,
) -> WeatherInfo:
    """Fetch current weather and a short daily forecast for coordinates."""
    safe_days = max(1, min(forecast_days, 7))
    client = http_client or get_http_client()
    base_url = current_app.config["WEATHER_BASE_URL"].rstrip("/")
    url = f"{base_url}/v1/forecast"

    payload = client.get_json(
        url,
        provider=PROVIDER_NAME,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": CURRENT_FIELDS,
            "daily": DAILY_FIELDS,
            "forecast_days": safe_days,
            "timezone": "auto",
        },
    )

    try:
        parsed = OpenMeteoForecastResponse.model_validate(payload)
    except ValidationError as exc:
        logger.warning("provider=%s reason=invalid_response", PROVIDER_NAME)
        raise ProviderResponseError(
            PROVIDER_NAME,
            "Weather response failed validation",
        ) from exc

    weather = _to_weather_info(parsed)
    logger.info(
        "provider=%s operation=forecast forecast_days=%s",
        PROVIDER_NAME,
        len(weather.forecast),
    )
    return weather


def _to_weather_info(parsed: OpenMeteoForecastResponse) -> WeatherInfo:
    current = CurrentWeather(
        time=parsed.current.time,
        temperature_c=parsed.current.temperature_2m,
        relative_humidity_percent=parsed.current.relative_humidity_2m,
        weather_code=parsed.current.weather_code,
        weather_description=describe_weather_code(parsed.current.weather_code),
        wind_speed_kmh=parsed.current.wind_speed_10m,
    )

    daily = parsed.daily
    forecast: list[DailyForecast] = []
    day_count = min(
        len(daily.time),
        len(daily.weather_code),
        len(daily.temperature_2m_max),
        len(daily.temperature_2m_min),
        len(daily.precipitation_sum),
    )
    for index in range(day_count):
        code = daily.weather_code[index]
        forecast.append(
            DailyForecast(
                date=daily.time[index],
                weather_code=code,
                weather_description=describe_weather_code(code),
                temperature_max_c=daily.temperature_2m_max[index],
                temperature_min_c=daily.temperature_2m_min[index],
                precipitation_sum_mm=daily.precipitation_sum[index],
            )
        )

    return WeatherInfo(
        timezone=parsed.timezone,
        current=current,
        forecast=forecast,
    )
