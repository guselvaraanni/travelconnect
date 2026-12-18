"""Application logging setup."""

from __future__ import annotations

import logging
from logging.config import dictConfig

from flask import Flask


def configure_logging(app: Flask) -> None:
    """Configure a simple, consistent logger for console output.

    We log to stderr so local development and future process managers
    both see the same stream. Provider response bodies stay out of logs.
    """
    level_name = str(app.config.get("LOG_LEVEL", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)

    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": (
                        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
                    ),
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                    "level": level,
                }
            },
            "root": {
                "handlers": ["console"],
                "level": level,
            },
            "loggers": {
                "travelconnect": {
                    "handlers": ["console"],
                    "level": level,
                    "propagate": False,
                },
                # Keep Werkzeug access logs visible but not noisy in tests.
                "werkzeug": {
                    "handlers": ["console"],
                    "level": logging.WARNING if app.testing else logging.INFO,
                    "propagate": False,
                },
            },
        }
    )

    app.logger.setLevel(level)
    app.logger.debug("Logging configured at level %s", level_name)


def get_logger(name: str = "travelconnect") -> logging.Logger:
    """Return a named logger under the travelconnect namespace."""
    return logging.getLogger(name)
