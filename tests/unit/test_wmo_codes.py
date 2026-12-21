"""Unit tests for WMO weather code labels."""

from app.integrations.wmo_codes import describe_weather_code


def test_known_weather_code_description():
    assert describe_weather_code(2) == "Partly cloudy"
    assert describe_weather_code(51) == "Light drizzle"


def test_unknown_weather_code_has_fallback_label():
    assert "Unknown weather code (1234)" == describe_weather_code(1234)
