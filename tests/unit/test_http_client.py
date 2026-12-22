"""Unit tests for the shared HTTP client error mapping and retries."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
import requests

from app.integrations.exceptions import (
    ProviderNotFoundError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.integrations.http_client import HttpClient


def _response(status_code: int, json_data=None):
    response = MagicMock()
    response.status_code = status_code
    if json_data is None:
        response.json.side_effect = ValueError("no json")
    else:
        response.json.return_value = json_data
    return response


def _client(session: MagicMock, *, max_retries: int = 2) -> HttpClient:
    return HttpClient(
        connect_timeout=1,
        read_timeout=1,
        max_retries=max_retries,
        retry_backoff_seconds=0.01,
        session=session,
    )


def test_get_json_returns_parsed_body():
    session = MagicMock()
    session.get.return_value = _response(200, {"ok": True})
    client = _client(session, max_retries=0)
    assert client.get_json("https://example.test", provider="demo") == {"ok": True}


def test_get_json_maps_timeout(monkeypatch):
    monkeypatch.setattr("app.integrations.http_client.time.sleep", lambda _: None)
    session = MagicMock()
    session.get.side_effect = requests.Timeout()
    client = _client(session)

    with pytest.raises(ProviderTimeoutError):
        client.get_json("https://example.test", provider="demo")

    assert session.get.call_count == 3


def test_get_json_maps_connection_error(monkeypatch):
    monkeypatch.setattr("app.integrations.http_client.time.sleep", lambda _: None)
    session = MagicMock()
    session.get.side_effect = requests.ConnectionError()
    client = _client(session)

    with pytest.raises(ProviderUnavailableError):
        client.get_json("https://example.test", provider="demo")

    assert session.get.call_count == 3


def test_get_json_maps_404_without_retry():
    session = MagicMock()
    session.get.return_value = _response(404, {"error": "missing"})
    client = _client(session)

    with pytest.raises(ProviderNotFoundError):
        client.get_json("https://example.test", provider="demo")

    assert session.get.call_count == 1


def test_get_json_retries_503_then_succeeds(monkeypatch):
    monkeypatch.setattr("app.integrations.http_client.time.sleep", lambda _: None)
    session = MagicMock()
    session.get.side_effect = [
        _response(503, {"error": "down"}),
        _response(200, {"ok": True}),
    ]
    client = _client(session)

    assert client.get_json("https://example.test", provider="demo") == {"ok": True}
    assert session.get.call_count == 2


def test_get_json_does_not_retry_500(monkeypatch):
    monkeypatch.setattr("app.integrations.http_client.time.sleep", lambda _: None)
    session = MagicMock()
    session.get.return_value = _response(500, {"error": "boom"})
    client = _client(session)

    with pytest.raises(ProviderUnavailableError) as exc:
        client.get_json("https://example.test", provider="demo")

    assert exc.value.retryable is False
    assert session.get.call_count == 1


def test_get_json_maps_invalid_json():
    session = MagicMock()
    session.get.return_value = _response(200, json_data=None)
    client = _client(session, max_retries=0)

    with pytest.raises(ProviderResponseError):
        client.get_json("https://example.test", provider="demo")
