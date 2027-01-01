from fastapi.testclient import TestClient

from app.main import app


def test_liveness() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_home_pt_br() -> None:
    with TestClient(app) as client:
        response = client.get("/?lang=pt-BR")
    assert response.status_code == 200
    assert "Importação inicial de arquivos EML e JSON" in response.text


def test_home_en_us() -> None:
    with TestClient(app) as client:
        response = client.get("/?lang=en-US")
    assert response.status_code == 200
    assert "Initial EML and JSON file import" in response.text


def test_import_rejects_oversized_body(monkeypatch) -> None:
    monkeypatch.setattr("app.main.MAX_IMPORT_BYTES", 3)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/imports?filename=mail.json",
            content=b"1234",
        )
    assert response.status_code == 413
