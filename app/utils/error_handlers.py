"""Central HTTP error responses.

Routes raise or return errors; these handlers keep the JSON shape consistent.
"""

from __future__ import annotations

from flask import Flask, jsonify, make_response
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from app.utils.exceptions import AppError
from app.utils.logger import get_logger

logger = get_logger("travelconnect.errors")


def _error_response(
    *,
    code: str,
    message: str,
    status: int,
    details: list[dict] | None = None,
):
    body = {
        "error": {
            "code": code,
            "message": message,
            "status": status,
        }
    }
    if details is not None:
        body["error"]["details"] = details
    return jsonify(body), status


def make_validation_error_response(error: ValidationError):
    """Convert flask-openapi3 / Pydantic validation failures to our error shape."""
    details = []
    for item in error.errors():
        details.append(
            {
                "loc": list(item.get("loc", [])),
                "msg": item.get("msg", "Invalid value"),
                "type": item.get("type"),
            }
        )
    response, status = _error_response(
        code="validation_error",
        message="Request validation failed.",
        status=422,
        details=details,
    )
    flask_response = make_response(response, status)
    flask_response.headers["Content-Type"] = "application/json"
    return flask_response


def register_error_handlers(app: Flask) -> None:
    """Attach JSON error handlers to the Flask application."""

    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError):
        return _error_response(
            code=exc.code,
            message=exc.message,
            status=exc.status,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        return _error_response(
            code=exc.name.lower().replace(" ", "_"),
            message=exc.description or exc.name,
            status=exc.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        # Log the full exception for developers. Clients only see a safe message.
        logger.exception("Unhandled application error: %s", exc)
        return _error_response(
            code="internal_server_error",
            message="An unexpected error occurred.",
            status=500,
        )
