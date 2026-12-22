"""Typed errors raised by external provider clients."""

from __future__ import annotations


class ProviderError(Exception):
    """Base class for all provider failures."""

    def __init__(self, provider: str, message: str) -> None:
        self.provider = provider
        self.message = message
        super().__init__(f"[{provider}] {message}")


class ProviderTimeoutError(ProviderError):
    """The provider did not respond within the configured timeout."""


class ProviderUnavailableError(ProviderError):
    """The provider returned a transient failure (5xx, connection error)."""

    def __init__(self, provider: str, message: str, *, retryable: bool = False) -> None:
        self.retryable = retryable
        super().__init__(provider, message)


class ProviderResponseError(ProviderError):
    """The provider response could not be parsed or validated."""


class ProviderNotFoundError(ProviderError):
    """The provider explicitly reported that the resource does not exist."""
