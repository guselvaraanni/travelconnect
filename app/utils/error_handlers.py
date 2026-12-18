"""Central HTTP error responses.

Routes raise or return errors; these handlers keep the JSON shape consistent.
"""

from __future__ import annotations

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from app.utils.logger import get_logger

logger = get_logger("travelconnect.errors")


def register_error_handlers(app: Flask) -> None:
    """Attach JSON error handlers to the Flask application."""

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        response = {
            "error": {
                "code": exc.name.lower().replace(" ", "_"),
                "message": exc.description or exc.name,
                "status": exc.code,
            }
        }
        return jsonify(response), exc.code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        # Log the full exception for developers. Clients only see a safe message.
        logger.exception("Unhandled application error: %s", exc)
        response = {
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected error occurred.",
                "status": 500,
            }
        }
        return jsonify(response), 500
