"""Database tests for destination persistence and saved destinations."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models.destination import Destination
from app.models.search_history import SearchHistory
from app.schemas.geocoding_schema import GeoLocation
from app.services.destination_service import (
    StoredDestinationNotFoundError,
    get_stored_destination,
    persist_locations,
    search_destinations,
)
from app.services.saved_destination_service import (
    SavedDestinationConflictError,
    SavedDestinationNotFoundError,
    delete_saved_destination,
    list_saved_destinations,
    save_destination,
)


def _chennai(**overrides) -> GeoLocation:
    data = {
        "provider_location_id": 1264527,
        "name": "Chennai",
        "latitude": 13.08784,
        "longitude": 80.27847,
        "country_code": "IN",
        "country_name": "India",
        "admin1": "Tamil Nadu",
        "population": 4681087,
        "timezone": "Asia/Kolkata",
        "elevation_m": 14.0,
    }
    data.update(overrides)
    return GeoLocation(**data)


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_persist_locations_inserts_then_updates_same_provider_id(app_ctx):
    first = persist_locations([_chennai()])
    second = persist_locations([_chennai(population=5000000)])

    assert first[0].id == second[0].id
    stored = get_stored_destination(first[0].id)
    assert stored.population == 5000000

    rows = list(db.session.scalars(select(Destination)))
    assert len(rows) == 1


def test_search_destinations_persists_and_records_history(app_ctx, monkeypatch):
    from app.services import destination_service

    monkeypatch.setattr(
        destination_service,
        "search_locations",
        lambda name, count=5: [_chennai()],
    )

    results = search_destinations("Chennai")

    assert results[0].id is not None
    history = list(db.session.scalars(select(SearchHistory)))
    assert len(history) == 1
    assert history[0].status == "success"
    assert history[0].selected_destination_id == results[0].id


def test_saved_destination_lifecycle(app_ctx):
    stored = persist_locations([_chennai()])[0]
    saved = save_destination(stored.id, note="Monsoon trip")

    listed = list_saved_destinations()
    assert len(listed) == 1
    assert listed[0].note == "Monsoon trip"
    assert listed[0].destination.name == "Chennai"

    with pytest.raises(SavedDestinationConflictError):
        save_destination(stored.id)

    delete_saved_destination(saved.id)
    assert list_saved_destinations() == []

    with pytest.raises(SavedDestinationNotFoundError):
        delete_saved_destination(saved.id)


def test_get_stored_destination_missing_id(app_ctx):
    with pytest.raises(StoredDestinationNotFoundError):
        get_stored_destination(999)
