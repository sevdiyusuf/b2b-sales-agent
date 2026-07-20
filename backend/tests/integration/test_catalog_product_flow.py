from uuid import uuid4

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_catalog_and_product_flow(async_test_client) -> None:
    suffix = uuid4().hex[:8]
    expected_sku = f"TEST-{suffix.upper()}"

    catalog_response = await async_test_client.post(
        "/api/v1/catalogs",
        json={
            "name": f"Integration Catalog {suffix}",
            "slug": f"integration-catalog-{suffix}",
            "description": "Created by integration test.",
        },
    )

    assert catalog_response.status_code == 201

    catalog = catalog_response.json()["data"]
    catalog_id = catalog["id"]

    product_response = await async_test_client.post(
        "/api/v1/products",
        json={
            "catalog_id": catalog_id,
            "sku": expected_sku,
            "name": "Integration Test Product",
            "manufacturer": "Test Manufacturer",
            "unit": "piece",
            "currency": "TRY",
            "list_price": "125.50",
            "is_active": True,
        },
    )

    assert product_response.status_code == 201

    product = product_response.json()["data"]
    product_id = product["id"]

    detail_response = await async_test_client.get(f"/api/v1/products/{product_id}")

    assert detail_response.status_code == 200
    assert detail_response.json()["data"]["sku"] == expected_sku

    list_response = await async_test_client.get(
        "/api/v1/products",
        params={"catalog_id": catalog_id},
    )

    assert list_response.status_code == 200
    assert len(list_response.json()["data"]) == 1

    duplicate_response = await async_test_client.post(
        "/api/v1/products",
        json={
            "catalog_id": catalog_id,
            "sku": expected_sku,
            "name": "Duplicate Product",
            "currency": "TRY",
        },
    )

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["error"]["code"] == "RESOURCE_CONFLICT"
