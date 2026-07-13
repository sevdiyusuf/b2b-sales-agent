from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_application_health() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "B2B Sales Agent API is running."
