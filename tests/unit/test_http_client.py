"""Unit tests for the shared HTTP client error mapping."""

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


def _client_with_response(status_code: int, json_data=None, text: str = ""):
    session = MagicMock()
    response = MagicMock()
    response.status_code = status_code
    response.text = text
    if json_data is None:
        response.json.side_effect = ValueError("no json")
    else:
        response.json.return_value = json_data
    session.get.return_value = response
    return HttpClient(connect_timeout=1, read_timeout=1, session=session)


def test_get_json_returns_parsed_body():
    client = _client_with_response(200, {"ok": True})
    assert client.get_json("https://example.test", provider="demo") == {"ok": True}


def test_get_json_maps_timeout():
    session = MagicMock()
    session.get.side_effect = requests.Timeout()
    client = HttpClient(connect_timeout=1, read_timeout=1, session=session)

    with pytest.raises(ProviderTimeoutError):
        client.get_json("https://example.test", provider="demo")


def test_get_json_maps_connection_error():
    session = MagicMock()
    session.get.side_effect = requests.ConnectionError()
    client = HttpClient(connect_timeout=1, read_timeout=1, session=session)

    with pytest.raises(ProviderUnavailableError):
        client.get_json("https://example.test", provider="demo")


def test_get_json_maps_404_and_5xx():
    with pytest.raises(ProviderNotFoundError):
        _client_with_response(404, {"error": "missing"}).get_json(
            "https://example.test",
            provider="demo",
        )

    with pytest.raises(ProviderUnavailableError):
        _client_with_response(503, {"error": "down"}).get_json(
            "https://example.test",
            provider="demo",
        )


def test_get_json_maps_invalid_json():
    with pytest.raises(ProviderResponseError):
        _client_with_response(200, json_data=None).get_json(
            "https://example.test",
            provider="demo",
        )
