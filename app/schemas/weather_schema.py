"""Schemas for Open-Meteo Forecast responses and our normalized weather."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OpenMeteoCurrentBlock(BaseModel):
    model_config = ConfigDict(extra="ignore")

    time: str
    temperature_2m: float
    relative_humidity_2m: int | None = None
    weather_code: int
    wind_speed_10m: float | None = None


class OpenMeteoDailyBlock(BaseModel):
    model_config = ConfigDict(extra="ignore")

    time: list[str]
    weather_code: list[int]
    temperature_2m_max: list[float]
    temperature_2m_min: list[float]
    precipitation_sum: list[float]


class OpenMeteoForecastResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    timezone: str
    current: OpenMeteoCurrentBlock
    daily: OpenMeteoDailyBlock


class CurrentWeather(BaseModel):
    time: str
    temperature_c: float
    relative_humidity_percent: int | None = None
    weather_code: int
    weather_description: str
    wind_speed_kmh: float | None = None


class DailyForecast(BaseModel):
    date: str
    weather_code: int
    weather_description: str
    temperature_max_c: float
    temperature_min_c: float
    precipitation_sum_mm: float


class WeatherInfo(BaseModel):
    timezone: str
    current: CurrentWeather
    forecast: list[DailyForecast] = Field(default_factory=list)
    source: str = "Open-Meteo"
