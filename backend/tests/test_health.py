from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings


def test_health_reports_database_and_schema(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["database"]["ok"] is True
    assert body["database"]["schema_up_to_date"] is True
    assert body["database"]["schema_revision"]
    # Aucun worker lancé pendant ce test : l'état est « dégradé », sans planter.
    assert body["worker"]["alive"] is False
    assert body["status"] == "degraded"
    assert set(body["tools"]) == {"pandoc", "tesseract"}


def test_health_is_ok_when_worker_heartbeat_is_fresh(client: TestClient) -> None:
    get_settings().heartbeat_file.write_text("test", encoding="utf-8")
    body = client.get("/api/v1/health").json()
    assert body["worker"]["alive"] is True
    assert body["status"] == "ok"


def test_unknown_route_returns_problem_json(client: TestClient) -> None:
    response = client.get("/api/v1/nexiste-pas")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "not_found"
    assert body["instance"] == "/api/v1/nexiste-pas"


def test_cors_allows_only_the_frontend_origin(client: TestClient) -> None:
    allowed = client.options(
        "/api/v1/health",
        headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "GET"},
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    refused = client.options(
        "/api/v1/health",
        headers={"Origin": "https://exemple.com", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in refused.headers
