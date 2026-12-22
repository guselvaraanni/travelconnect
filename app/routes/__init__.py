"""HTTP route blueprints."""

from flask_openapi3 import OpenAPI

from app.routes.destination_routes import destination_bp
from app.routes.health_routes import health_bp


def register_blueprints(app: OpenAPI) -> None:
    """Register every HTTP blueprint on the application."""
    app.register_api(health_bp)
    app.register_api(destination_bp)
