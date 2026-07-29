from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint_returns_expected_payload() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "project-management-mvp"}


def test_root_serves_frontend_build_when_available() -> None:
    build_path = Path(__file__).resolve().parents[1] / ".." / "frontend" / "out" / "index.html"

    response = client.get("/")

    assert response.status_code == 200
    if build_path.exists():
        assert "Kanban Studio" in response.text
    else:
        assert "Frontend build not ready yet" in response.text
