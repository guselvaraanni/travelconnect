"""Shared HTTP helper for outbound provider calls.

Phase 2 focuses on timeouts and clear errors.
Retries arrive in Phase 5.
"""

from __future__ import annotations

import time
from typing import Any

import requests
from flask import current_app

from app.integrations.exceptions import (
    ProviderNotFoundError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.utils.logger import get_logger

logger = get_logger("travelconnect.http")


class HttpClient:
    """Thin wrapper around requests with TravelConnect defaults."""

    def __init__(
        self,
        *,
        connect_timeout: float,
        read_timeout: float,
        session: requests.Session | None = None,
    ) -> None:
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.session = session or requests.Session()

    def get_json(
        self,
        url: str,
        *,
        provider: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        """Perform a GET request and return parsed JSON.

        Raises typed provider errors. Never logs response bodies.
        """
        started = time.perf_counter()
        try:
            response = self.session.get(
                url,
                params=params,
                headers=headers,
                timeout=(self.connect_timeout, self.read_timeout),
            )
        except requests.Timeout as exc:
            duration_ms = (time.perf_counter() - started) * 1000
            logger.warning(
                "provider=%s operation=GET status=timeout duration_ms=%.1f url=%s",
                provider,
                duration_ms,
                url,
            )
            raise ProviderTimeoutError(
                provider,
                f"Request timed out after {self.connect_timeout}/{self.read_timeout}s",
            ) from exc
        except requests.RequestException as exc:
            duration_ms = (time.perf_counter() - started) * 1000
            logger.warning(
                "provider=%s operation=GET status=connection_error duration_ms=%.1f url=%s",
                provider,
                duration_ms,
                url,
            )
            raise ProviderUnavailableError(
                provider,
                "Could not connect to provider",
            ) from exc

        duration_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "provider=%s operation=GET status=%s duration_ms=%.1f",
            provider,
            response.status_code,
            duration_ms,
        )

        if response.status_code == 404:
            raise ProviderNotFoundError(provider, "Resource not found")

        if response.status_code >= 500 or response.status_code == 429:
            raise ProviderUnavailableError(
                provider,
                f"Provider returned HTTP {response.status_code}",
            )

        if response.status_code >= 400:
            raise ProviderResponseError(
                provider,
                f"Provider returned HTTP {response.status_code}",
            )

        try:
            return response.json()
        except ValueError as exc:
            raise ProviderResponseError(
                provider,
                "Provider returned invalid JSON",
            ) from exc


def get_http_client() -> HttpClient:
    """Build an HttpClient from the active Flask application config."""
    return HttpClient(
        connect_timeout=float(current_app.config["HTTP_CONNECT_TIMEOUT_SECONDS"]),
        read_timeout=float(current_app.config["HTTP_READ_TIMEOUT_SECONDS"]),
    )
