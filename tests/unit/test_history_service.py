"""Unit tests for search history recording and listing."""

from __future__ import annotations

import pytest

from app.services.history_service import (
    STATUS_NOT_FOUND,
    STATUS_SUCCESS,
    list_search_history,
    record_search,
)


@pytest.fixture()
def app_ctx(app):
    with app.app_context():
        yield app


def test_list_search_history_returns_newest_first(app_ctx):
    record_search(query_text="Paris", matched_count=1, status=STATUS_SUCCESS)
    record_search(query_text="Chennai", matched_count=1, status=STATUS_SUCCESS)

    rows = list_search_history(limit=10)

    assert [row.query_text for row in rows] == ["Chennai", "Paris"]
    assert rows[0].normalized_query == "chennai"


def test_not_found_history_has_no_selected_destination(app_ctx):
    entry = record_search(
        query_text="Nowhereville",
        matched_count=0,
        status=STATUS_NOT_FOUND,
    )

    assert entry.status == "not_found"
    assert entry.selected_destination_id is None
    assert entry.matched_count == 0
