import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_readiness_connects_to_postgresql(async_test_client) -> None:
    response = await async_test_client.get("/api/v1/health/ready")

    assert response.status_code == 200

    body = response.json()

    assert body["data"]["status"] == "ready"
    assert body["data"]["database"] == "reachable"
    assert "b2b_sales_agent" in body["data"]["message"]
    assert body["meta"]["request_id"]
