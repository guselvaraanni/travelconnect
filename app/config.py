"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root when present. Missing file is fine.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return int(value)


class Config:
    """Shared settings for every environment."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/travelconnect",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

    GEOCODING_BASE_URL = os.getenv(
        "GEOCODING_BASE_URL",
        "https://geocoding-api.open-meteo.com",
    )
    WEATHER_BASE_URL = os.getenv(
        "WEATHER_BASE_URL",
        "https://api.open-meteo.com",
    )
    COUNTRY_BASE_URL = os.getenv(
        "COUNTRY_BASE_URL",
        "https://countries.dev",
    )

    HTTP_CONNECT_TIMEOUT_SECONDS = _env_int("HTTP_CONNECT_TIMEOUT_SECONDS", 3)
    HTTP_READ_TIMEOUT_SECONDS = _env_int("HTTP_READ_TIMEOUT_SECONDS", 8)
    HTTP_MAX_RETRIES = _env_int("HTTP_MAX_RETRIES", 2)
    HTTP_RETRY_BACKOFF_SECONDS = float(os.getenv("HTTP_RETRY_BACKOFF_SECONDS", "0.3"))

    CACHE_TTL_GEOCODING_SECONDS = _env_int("CACHE_TTL_GEOCODING_SECONDS", 86400)
    CACHE_TTL_WEATHER_SECONDS = _env_int("CACHE_TTL_WEATHER_SECONDS", 1800)
    CACHE_TTL_COUNTRY_SECONDS = _env_int("CACHE_TTL_COUNTRY_SECONDS", 604800)


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    """In-memory SQLite so Phase 1 tests run without a local PostgreSQL."""

    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}


class ProductionConfig(Config):
    DEBUG = False


config_by_name: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name: str | None = None) -> type[Config]:
    """Resolve a config class from FLASK_ENV or an explicit name."""
    env_name = (name or os.getenv("FLASK_ENV", "development")).strip().lower()
    return config_by_name.get(env_name, DevelopmentConfig)
