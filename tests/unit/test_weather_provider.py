"""Mocked unit tests for the Open-Meteo weather provider."""

from __future__ import annotations

import pytest

from app.integrations import weather_provider
from app.integrations.exceptions import ProviderResponseError
from app.integrations.http_client import HttpClient


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_get_weather_normalizes_current_and_forecast(app_ctx):
    payload = {
        "timezone": "Asia/Kolkata",
        "current": {
            "time": "2026-12-18T10:45",
            "temperature_2m": 29.8,
            "relative_humidity_2m": 59,
            "weather_code": 2,
            "wind_speed_10m": 7.7,
        },
        "daily": {
            "time": ["2026-12-18", "2026-12-19"],
            "weather_code": [51, 3],
            "temperature_2m_max": [30.6, 29.7],
            "temperature_2m_min": [24.0, 24.2],
            "precipitation_sum": [0.10, 0.00],
        },
    }

    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            assert url.endswith("/v1/forecast")
            assert params["latitude"] == 13.08784
            assert params["longitude"] == 80.27847
            assert params["timezone"] == "auto"
            assert params["forecast_days"] == 3
            return payload

    weather = weather_provider.get_weather(
        13.08784,
        80.27847,
        forecast_days=3,
        http_client=FakeClient(),
    )

    assert weather.timezone == "Asia/Kolkata"
    assert weather.current.temperature_c == 29.8
    assert weather.current.weather_code == 2
    assert weather.current.weather_description == "Partly cloudy"
    assert len(weather.forecast) == 2
    assert weather.forecast[0].weather_description == "Light drizzle"
    assert weather.forecast[0].precipitation_sum_mm == 0.10
    assert weather.source == "Open-Meteo"


def test_get_weather_raises_on_invalid_payload(app_ctx):
    class FakeClient(HttpClient):
        def __init__(self):
            pass

        def get_json(self, url, *, provider, params=None, headers=None):
            return {"timezone": "UTC"}

    with pytest.raises(ProviderResponseError):
        weather_provider.get_weather(1.0, 2.0, http_client=FakeClient())
