"""Integration tests for saved destinations, stored lookup, and history."""

from __future__ import annotations

from app.integrations.exceptions import ProviderUnavailableError
from app.schemas.geocoding_schema import GeoLocation
from app.services.destination_service import persist_locations


def _seed_chennai(app) -> int:
    location = GeoLocation(
        provider_location_id=1264527,
        name="Chennai",
        latitude=13.08784,
        longitude=80.27847,
        country_code="IN",
        country_name="India",
        admin1="Tamil Nadu",
        population=4681087,
    )
    with app.app_context():
        return persist_locations([location])[0].id


def test_get_stored_destination(client, app):
    destination_id = _seed_chennai(app)

    response = client.get(f"/api/v1/destinations/{destination_id}")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["id"] == destination_id
    assert payload["name"] == "Chennai"


def test_get_missing_stored_destination(client):
    response = client.get("/api/v1/destinations/999")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "destination_not_found"


def test_saved_destination_http_flow(client, app):
    destination_id = _seed_chennai(app)

    created = client.post(
        "/api/v1/saved-destinations",
        json={"destination_id": destination_id, "note": "Weekend plan"},
    )
    assert created.status_code == 201
    saved_id = created.get_json()["id"]
    assert created.headers["Location"].endswith(f"/saved-destinations/{saved_id}")

    listed = client.get("/api/v1/saved-destinations")
    assert listed.status_code == 200
    assert listed.get_json()["count"] == 1

    duplicate = client.post(
        "/api/v1/saved-destinations",
        json={"destination_id": destination_id},
    )
    assert duplicate.status_code == 409

    deleted = client.delete(f"/api/v1/saved-destinations/{saved_id}")
    assert deleted.status_code == 204

    empty = client.get("/api/v1/saved-destinations")
    assert empty.get_json() == {"items": [], "count": 0}


def test_save_unknown_destination_returns_404(client):
    response = client.post("/api/v1/saved-destinations", json={"destination_id": 42})
    assert response.status_code == 404


def test_search_history_endpoint(client, app, monkeypatch):
    from app.services import destination_service

    monkeypatch.setattr(
        destination_service,
        "search_locations",
        lambda name, count=5: [
            GeoLocation(
                provider_location_id=1264527,
                name="Chennai",
                latitude=13.08784,
                longitude=80.27847,
                country_code="IN",
                country_name="India",
                population=4681087,
            )
        ],
    )

    search = client.get("/api/v1/destinations/search?city=Chennai")
    assert search.status_code == 200
    assert search.get_json()["items"][0]["id"] is not None

    history = client.get("/api/v1/search-history")
    assert history.status_code == 200
    payload = history.get_json()
    assert payload["count"] == 1
    assert payload["items"][0]["query_text"] == "Chennai"
    assert payload["items"][0]["status"] == "success"


def test_summary_requires_city_or_destination_id(client):
    response = client.get("/api/v1/destinations/summary")
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"


def test_summary_by_destination_id(client, app, monkeypatch):
    from app.services import aggregation_service

    destination_id = _seed_chennai(app)

    def weather_down(lat, lon, forecast_days=3):
        raise ProviderUnavailableError("open-meteo-weather", "down")

    def country_down(code):
        raise ProviderUnavailableError("countries.dev", "down")

    monkeypatch.setattr(aggregation_service, "get_destination_weather", weather_down)
    monkeypatch.setattr(aggregation_service, "get_destination_country", country_down)

    response = client.get(f"/api/v1/destinations/summary?destination_id={destination_id}")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["destination"]["id"] == destination_id
    assert payload["destination"]["name"] == "Chennai"
    assert payload["providers"]["geocoding"]["status"] == "ok"
