"""Unit tests for configuration helpers."""

from __future__ import annotations

from app.config import TestingConfig, get_config


def test_get_config_defaults_to_development():
    config = get_config("development")
    assert config.DEBUG is True


def test_testing_config_uses_sqlite_by_default():
    assert TestingConfig.SQLALCHEMY_DATABASE_URI.startswith("sqlite://")
    assert TestingConfig.TESTING is True


def test_unknown_config_name_falls_back_to_development():
    config = get_config("not-a-real-env")
    assert config.DEBUG is True
