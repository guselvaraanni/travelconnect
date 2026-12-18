"""Shared pytest fixtures for TravelConnect."""

from __future__ import annotations

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    """Build an application configured for testing.

    TestingConfig uses an in-memory SQLite database so Phase 1 health
    tests do not require a running PostgreSQL instance.
    """
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Flask test client for HTTP assertions."""
    return app.test_client()
