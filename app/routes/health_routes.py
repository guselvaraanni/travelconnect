"""Health-check endpoint.

This is the first route clients and operators can call to ask:
"Is the process up, and can it talk to PostgreSQL?"
"""

from __future__ import annotations

from datetime import datetime, timezone

from flask_openapi3 import APIBlueprint, Tag
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.extensions import db
from app.utils.logger import get_logger

logger = get_logger("travelconnect.health")

health_tag = Tag(name="health", description="Service health checks")
health_bp = APIBlueprint("health", __name__)


class ComponentStatus(BaseModel):
    status: str = Field(description="ok or unavailable")
    detail: str | None = Field(
        default=None,
        description="Optional human-readable detail for failures",
    )


class HealthResponse(BaseModel):
    status: str = Field(description="ok when every checked dependency is healthy")
    service: str = Field(description="Service name")
    timestamp: str = Field(description="UTC ISO-8601 timestamp")
    checks: dict[str, ComponentStatus]


def _check_database() -> ComponentStatus:
    """Run a trivial query so we know the engine can open a connection."""
    try:
        db.session.execute(text("SELECT 1"))
        return ComponentStatus(status="ok")
    except Exception as exc:  # noqa: BLE001 - health must never raise
        logger.warning("Database health check failed: %s", exc)
        return ComponentStatus(status="unavailable", detail="database connection failed")


@health_bp.get(
    "/health",
    tags=[health_tag],
    summary="Application health check",
    description=(
        "Returns process health and a PostgreSQL connectivity check. "
        "Responds with HTTP 200 when healthy and HTTP 503 when the database is down."
    ),
    responses={200: HealthResponse, 503: HealthResponse},
)
def health_check():
    database = _check_database()
    overall = "ok" if database.status == "ok" else "degraded"
    payload = HealthResponse(
        status=overall,
        service="travelconnect",
        timestamp=datetime.now(timezone.utc).isoformat(),
        checks={"database": database},
    )
    status_code = 200 if overall == "ok" else 503
    return payload.model_dump(exclude_none=True), status_code
