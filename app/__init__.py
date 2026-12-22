"""TravelConnect application factory.

create_app() builds a configured Flask/OpenAPI app. Tests and run.py
both call this function so configuration stays in one place.
"""

from __future__ import annotations

from flask_openapi3 import Info, OpenAPI

from app.config import get_config
from app.extensions import db, migrate
from app import models as _models  # noqa: F401  # register tables with SQLAlchemy
from app.routes import register_blueprints
from app.utils.error_handlers import (
    make_validation_error_response,
    register_error_handlers,
)
from app.utils.logger import configure_logging, get_logger


def create_app(config_name: str | None = None) -> OpenAPI:
    """Create and configure the TravelConnect Flask application."""
    config = get_config(config_name)

    app = OpenAPI(
        __name__,
        info=Info(
            title="TravelConnect API",
            version="0.1.0",
            description=(
                "Travel information aggregation API. "
                "Search a city, then combine geography, weather, and country data."
            ),
        ),
        doc_prefix="/docs",
        # Swagger UI is enough for local exploration during early phases.
        doc_ui=True,
        validation_error_status=422,
        validation_error_callback=make_validation_error_response,
    )
    app.config.from_object(config)

    configure_logging(app)
    logger = get_logger("travelconnect.app")

    db.init_app(app)
    migrate.init_app(app, db)

    register_error_handlers(app)
    register_blueprints(app)

    logger.info(
        "TravelConnect started with config=%s database=%s",
        config_name or app.config.get("ENV", "development"),
        _safe_database_label(app.config.get("SQLALCHEMY_DATABASE_URI", "")),
    )
    return app


def _safe_database_label(uri: str) -> str:
    """Log the database backend without printing credentials."""
    if not uri:
        return "unset"
    if "://" not in uri:
        return "custom"
    scheme, remainder = uri.split("://", 1)
    if "@" in remainder:
        remainder = remainder.rsplit("@", 1)[-1]
    return f"{scheme}://{remainder}"
