"""Integration tests for the health endpoint."""

from __future__ import annotations


def test_health_returns_ok_when_database_is_reachable(client):
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["service"] == "travelconnect"
    assert payload["checks"]["database"]["status"] == "ok"
    assert "timestamp" in payload


def test_health_returns_json_content_type(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.content_type.startswith("application/json")


def test_health_reports_degraded_when_database_query_fails(client, monkeypatch):
    from app.routes import health_routes

    monkeypatch.setattr(
        health_routes,
        "_check_database",
        lambda: health_routes.ComponentStatus(
            status="unavailable",
            detail="database connection failed",
        ),
    )

    response = client.get("/health")

    assert response.status_code == 503
    payload = response.get_json()
    assert payload["status"] == "degraded"
    assert payload["checks"]["database"]["status"] == "unavailable"
    assert payload["checks"]["database"]["detail"] == "database connection failed"
