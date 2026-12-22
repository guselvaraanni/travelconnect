"""Application-level errors that map cleanly to HTTP responses."""

from __future__ import annotations


class AppError(Exception):
    """An expected failure that routes can turn into a JSON error body."""

    def __init__(self, *, code: str, message: str, status: int) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)
