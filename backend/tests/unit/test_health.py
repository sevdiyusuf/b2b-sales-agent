from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_liveness_endpoint_returns_standard_response() -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200

    body = response.json()

    assert body["data"]["status"] == "ok"
    assert body["data"]["service"] == "B2B Sales Agent API"
    assert body["meta"]["request_id"]

    assert response.headers["X-Request-ID"]
    assert response.headers["X-Process-Time-Ms"]


def test_root_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "B2B Sales Agent API is running."
    assert response.json()["version"] == "0.2.1"


def test_unknown_route_returns_standard_error() -> None:
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404

    body = response.json()

    assert body["error"]["code"] == "ROUTE_NOT_FOUND"
    assert body["error"]["message"]
    assert body["meta"]["request_id"]


def test_client_request_id_is_preserved() -> None:
    request_id = "sprint-5-test-request"

    response = client.get(
        "/api/v1/health/live",
        headers={"X-Request-ID": request_id},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id
    assert response.json()["meta"]["request_id"] == request_id
