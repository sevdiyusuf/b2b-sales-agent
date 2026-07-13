import pytest
from app.main import app
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

client = TestClient(app)


def test_readiness_connects_to_postgresql() -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200

    body = response.json()

    assert body["data"]["status"] == "ready"
    assert body["data"]["database"] == "reachable"
    assert "b2b_sales_agent" in body["data"]["message"]
    assert body["meta"]["request_id"]
