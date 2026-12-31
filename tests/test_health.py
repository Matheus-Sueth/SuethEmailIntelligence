from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def test_ready_when_required_dependencies_respond() -> None:
    with patch("app.main.check_dependencies", return_value={
        "mysql": "ok", "redis": "ok", "ollama": "unavailable", "ollama_model": "unknown"
    }):
        response = TestClient(app).get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_not_ready_when_database_is_down() -> None:
    with patch("app.main.check_dependencies", return_value={
        "mysql": "unavailable", "redis": "ok", "ollama": "ok", "ollama_model": "available"
    }):
        response = TestClient(app).get("/health/ready")
    assert response.status_code == 503
