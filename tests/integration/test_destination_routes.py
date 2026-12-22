"""Integration tests for destination search and summary endpoints."""

from __future__ import annotations

from app.schemas.country_schema import CountryInfo
from app.schemas.geocoding_schema import GeoLocation
from app.schemas.weather_schema import CurrentWeather, WeatherInfo
from app.services.destination_service import DestinationNotFoundError, GeocodingUnavailableError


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


def _summary_payload():
    from app.schemas.response_schema import DestinationSummaryResponse, ProviderStatus

    return DestinationSummaryResponse(
        query="Chennai",
        destination=_chennai(),
        country=CountryInfo(
            name="India",
            country_code="IN",
            capital="New Delhi",
            region="Asia",
            currencies=[],
            languages=["Hindi", "English"],
        ),
        weather=WeatherInfo(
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
        ),
        providers={
            "geocoding": ProviderStatus(status="ok"),
            "weather": ProviderStatus(status="ok"),
            "country": ProviderStatus(status="ok"),
        },
    )


def test_search_returns_matches(client, monkeypatch):
    from app.routes import destination_routes

    monkeypatch.setattr(
        destination_routes,
        "search_destinations",
        lambda city, count=5: [_chennai()],
    )

    response = client.get("/api/v1/destinations/search?city=Chennai")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["query"] == "Chennai"
    assert payload["count"] == 1
    assert payload["items"][0]["name"] == "Chennai"
    assert payload["items"][0]["country_code"] == "IN"


def test_search_rejects_missing_city(client):
    response = client.get("/api/v1/destinations/search")

    assert response.status_code == 422
    payload = response.get_json()
    assert payload["error"]["code"] == "validation_error"
    assert payload["error"]["status"] == 422


def test_search_rejects_short_city(client):
    response = client.get("/api/v1/destinations/search?city=A")

    assert response.status_code == 422
    payload = response.get_json()
    assert payload["error"]["code"] == "validation_error"


def test_search_returns_404_for_unknown_city(client, monkeypatch):
    from app.routes import destination_routes

    def missing(city, count=5):
        raise DestinationNotFoundError(city)

    monkeypatch.setattr(destination_routes, "search_destinations", missing)

    response = client.get("/api/v1/destinations/search?city=NotARealCityXYZ")

    assert response.status_code == 404
    payload = response.get_json()
    assert payload["error"]["code"] == "destination_not_found"


def test_search_returns_503_when_geocoding_is_down(client, monkeypatch):
    from app.routes import destination_routes

    def down(city, count=5):
        raise GeocodingUnavailableError()

    monkeypatch.setattr(destination_routes, "search_destinations", down)

    response = client.get("/api/v1/destinations/search?city=Chennai")

    assert response.status_code == 503
    payload = response.get_json()
    assert payload["error"]["code"] == "geocoding_unavailable"


def test_summary_returns_unified_payload(client, monkeypatch):
    from app.routes import destination_routes

    monkeypatch.setattr(
        destination_routes,
        "build_destination_summary",
        lambda city=None, destination_id=None, forecast_days=3: _summary_payload(),
    )

    response = client.get("/api/v1/destinations/summary?city=Chennai")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["destination"]["name"] == "Chennai"
    assert payload["country"]["capital"] == "New Delhi"
    assert payload["weather"]["current"]["weather_description"] == "Mainly clear"
    assert payload["providers"]["geocoding"]["status"] == "ok"


def test_summary_partial_failure_still_returns_200(client, monkeypatch):
    from app.routes import destination_routes
    from app.schemas.response_schema import DestinationSummaryResponse, ProviderStatus

    partial = DestinationSummaryResponse(
        query="Chennai",
        destination=_chennai(),
        country=None,
        weather=None,
        providers={
            "geocoding": ProviderStatus(status="ok"),
            "weather": ProviderStatus(status="unavailable"),
            "country": ProviderStatus(status="unavailable"),
        },
    )
    monkeypatch.setattr(
        destination_routes,
        "build_destination_summary",
        lambda city=None, destination_id=None, forecast_days=3: partial,
    )

    response = client.get("/api/v1/destinations/summary?city=Chennai")

    assert response.status_code == 200
    payload = response.get_json()
    assert "weather" not in payload or payload["weather"] is None
    assert payload["providers"]["weather"]["status"] == "unavailable"
    assert payload["destination"]["name"] == "Chennai"
