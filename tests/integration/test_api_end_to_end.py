"""End-to-end API tests with mocked providers and a real database."""

from __future__ import annotations

from app.integrations.exceptions import ProviderTimeoutError, ProviderUnavailableError
from tests.helpers import stub_providers


def test_search_returns_stored_id_and_reuses_geocode_cache(client, monkeypatch):
    calls = stub_providers(monkeypatch)

    first = client.get("/api/v1/destinations/search?city=Chennai")
    second = client.get("/api/v1/destinations/search?city=Chennai")

    assert first.status_code == 200
    assert second.status_code == 200
    destination_id = first.get_json()["items"][0]["id"]
    assert destination_id is not None
    assert second.get_json()["items"][0]["id"] == destination_id
    assert calls["geocode"] == 1


def test_unknown_city_returns_404_and_records_history(client, monkeypatch):
    stub_providers(monkeypatch, geocode_results=[])

    response = client.get("/api/v1/destinations/search?city=NotARealCityXYZ")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "destination_not_found"

    history = client.get("/api/v1/search-history")
    assert history.status_code == 200
    assert history.get_json()["items"][0]["status"] == "not_found"


def test_geocoding_timeout_returns_503(client, monkeypatch):
    from app.services import destination_service

    def boom(name, count=5):
        raise ProviderTimeoutError("open-meteo-geocoding", "timed out")

    monkeypatch.setattr(destination_service, "search_locations", boom)

    response = client.get("/api/v1/destinations/search?city=Chennai")

    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "geocoding_unavailable"


def test_summary_returns_combined_payload_from_mocked_providers(client, monkeypatch):
    stub_providers(monkeypatch)

    response = client.get("/api/v1/destinations/summary?city=Chennai&forecast_days=1")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["destination"]["id"] is not None
    assert payload["destination"]["name"] == "Chennai"
    assert payload["country"]["capital"] == "New Delhi"
    assert payload["weather"]["current"]["temperature_c"] == 27.7
    assert payload["providers"]["weather"]["status"] == "ok"
    assert payload["providers"]["country"]["status"] == "ok"


def test_summary_partial_provider_failure_returns_200(client, monkeypatch):
    from app.services import weather_service

    stub_providers(monkeypatch)

    def weather_down(latitude, longitude, forecast_days=3):
        raise ProviderUnavailableError("open-meteo-weather", "down")

    monkeypatch.setattr(weather_service, "get_weather", weather_down)

    response = client.get("/api/v1/destinations/summary?city=Chennai")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["destination"]["name"] == "Chennai"
    assert payload["providers"]["weather"]["status"] == "unavailable"
    assert payload["providers"]["country"]["status"] == "ok"
    assert "weather" not in payload


def test_summary_rejects_city_and_destination_id_together(client):
    response = client.get("/api/v1/destinations/summary?city=Chennai&destination_id=1")

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"


def test_invalid_query_ranges_return_422(client):
    search = client.get("/api/v1/destinations/search?city=Chennai&count=99")
    summary = client.get("/api/v1/destinations/summary?city=Chennai&forecast_days=99")
    history = client.get("/api/v1/search-history?limit=0")

    assert search.status_code == 422
    assert summary.status_code == 422
    assert history.status_code == 422


def test_saved_destination_validation_and_missing_delete(client):
    missing_body = client.post("/api/v1/saved-destinations", json={})
    invalid_id = client.post("/api/v1/saved-destinations", json={"destination_id": 0})
    missing_delete = client.delete("/api/v1/saved-destinations/999")

    assert missing_body.status_code == 422
    assert invalid_id.status_code == 422
    assert missing_delete.status_code == 404
    assert missing_delete.get_json()["error"]["code"] == "saved_destination_not_found"


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    payload = response.get_json()
    assert payload["error"]["code"] == "not_found"
    assert payload["error"]["status"] == 404
