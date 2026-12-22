"""Shared HTTP helper for outbound provider calls."""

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

RETRYABLE_STATUS_CODES = {429, 502, 503, 504}


class HttpClient:
    """Thin wrapper around requests with TravelConnect defaults."""

    def __init__(
        self,
        *,
        connect_timeout: float,
        read_timeout: float,
        max_retries: int = 2,
        retry_backoff_seconds: float = 0.3,
        session: requests.Session | None = None,
    ) -> None:
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.max_retries = max(0, max_retries)
        self.retry_backoff_seconds = max(0.0, retry_backoff_seconds)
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

        Retries only timeouts, connection errors, and HTTP 429/502/503/504.
        Never retries indefinitely. Never logs response bodies.
        """
        last_error: Exception | None = None
        attempts = self.max_retries + 1

        for attempt in range(1, attempts + 1):
            try:
                return self._get_json_once(
                    url,
                    provider=provider,
                    params=params,
                    headers=headers,
                    attempt=attempt,
                )
            except ProviderTimeoutError as exc:
                last_error = exc
                if attempt > self.max_retries:
                    raise
                self._sleep_before_retry(provider, attempt, "timeout")
            except ProviderUnavailableError as exc:
                last_error = exc
                if not exc.retryable or attempt > self.max_retries:
                    raise
                self._sleep_before_retry(provider, attempt, "unavailable")

        if last_error is not None:
            raise last_error
        raise ProviderUnavailableError(provider, "Provider request failed")

    def _get_json_once(
        self,
        url: str,
        *,
        provider: str,
        params: dict[str, Any] | None,
        headers: dict[str, str] | None,
        attempt: int,
    ) -> Any:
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
                "provider=%s operation=GET status=timeout attempt=%s duration_ms=%.1f url=%s",
                provider,
                attempt,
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
                "provider=%s operation=GET status=connection_error attempt=%s duration_ms=%.1f url=%s",
                provider,
                attempt,
                duration_ms,
                url,
            )
            raise ProviderUnavailableError(
                provider,
                "Could not connect to provider",
                retryable=True,
            ) from exc

        duration_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "provider=%s operation=GET status=%s attempt=%s duration_ms=%.1f",
            provider,
            response.status_code,
            attempt,
            duration_ms,
        )

        if response.status_code == 404:
            raise ProviderNotFoundError(provider, "Resource not found")

        if response.status_code in RETRYABLE_STATUS_CODES:
            raise ProviderUnavailableError(
                provider,
                f"Provider returned HTTP {response.status_code}",
                retryable=True,
            )

        if response.status_code >= 500:
            raise ProviderUnavailableError(
                provider,
                f"Provider returned HTTP {response.status_code}",
                retryable=False,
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

    def _sleep_before_retry(self, provider: str, attempt: int, reason: str) -> None:
        delay = self.retry_backoff_seconds * (2 ** (attempt - 1))
        logger.warning(
            "provider=%s operation=GET status=retrying reason=%s attempt=%s delay_s=%.2f",
            provider,
            reason,
            attempt,
            delay,
        )
        time.sleep(delay)


def get_http_client() -> HttpClient:
    """Build an HttpClient from the active Flask application config."""
    return HttpClient(
        connect_timeout=float(current_app.config["HTTP_CONNECT_TIMEOUT_SECONDS"]),
        read_timeout=float(current_app.config["HTTP_READ_TIMEOUT_SECONDS"]),
        max_retries=int(current_app.config.get("HTTP_MAX_RETRIES", 2)),
        retry_backoff_seconds=float(
            current_app.config.get("HTTP_RETRY_BACKOFF_SECONDS", 0.3)
        ),
    )
