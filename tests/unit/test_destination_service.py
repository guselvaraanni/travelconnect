"""Unit tests for destination search business rules."""

from __future__ import annotations

import pytest

from app.integrations.exceptions import ProviderTimeoutError
from app.schemas.geocoding_schema import GeoLocation
from app.services import destination_service
from app.utils.exceptions import AppError


def _place(**overrides) -> GeoLocation:
    data = {
        "provider_location_id": 1,
        "name": "Paris",
        "latitude": 48.85,
        "longitude": 2.35,
        "country_code": "FR",
        "country_name": "France",
        "population": 1000,
    }
    data.update(overrides)
    return GeoLocation(**data)


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_search_destinations_sorts_by_population(app_ctx, monkeypatch):
    monkeypatch.setattr(
        destination_service,
        "search_locations",
        lambda name, count=5: [
            _place(provider_location_id=2, name="Paris", population=20_000),
            _place(provider_location_id=1, name="Paris", population=2_100_000),
        ],
    )

    results = destination_service.search_destinations("Paris", count=5)

    assert [item.population for item in results] == [2_100_000, 20_000]


def test_search_destinations_raises_not_found(app_ctx, monkeypatch):
    monkeypatch.setattr(
        destination_service,
        "search_locations",
        lambda name, count=5: [],
    )

    with pytest.raises(destination_service.DestinationNotFoundError) as exc:
        destination_service.search_destinations("Nowhereville")

    assert exc.value.status == 404


def test_search_destinations_maps_provider_failure(app_ctx, monkeypatch):
    def boom(name, count=5):
        raise ProviderTimeoutError("open-meteo-geocoding", "timed out")

    monkeypatch.setattr(destination_service, "search_locations", boom)

    with pytest.raises(destination_service.GeocodingUnavailableError) as exc:
        destination_service.search_destinations("Chennai")

    assert exc.value.status == 503


def test_normalize_city_rejects_short_name():
    with pytest.raises(AppError) as exc:
        destination_service.normalize_city("A")

    assert exc.value.status == 422
