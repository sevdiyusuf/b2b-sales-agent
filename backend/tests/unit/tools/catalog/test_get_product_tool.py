from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from app.core.exceptions import ResourceNotFoundError
from app.domain.entities.product import Product
from app.tools.catalog import GetProductInput, GetProductOutput, GetProductTool
from app.tools.context import ToolContext
from app.tools.registry import ToolRegistry


@pytest.fixture
def mock_product_service():
    return AsyncMock()


@pytest.fixture
def get_product_tool(mock_product_service):
    return GetProductTool(mock_product_service)


@pytest.fixture
def sample_product():
    return Product(
        id=uuid4(),
        catalog_id=uuid4(),
        sku="TEST-001",
        name="Test Product",
        description="Test Description",
        manufacturer="Test Manufacturer",
        unit="piece",
        currency="TRY",
        list_price=Decimal("125.50"),
        is_active=True,
    )


class TestGetProductTool:
    def test_tool_name_correct(self):
        assert GetProductTool.name == "catalog.get_product"

    @pytest.mark.asyncio
    async def test_service_get_by_id_called_with_correct_id(
        self, get_product_tool, mock_product_service, sample_product
    ):
        mock_product_service.get_by_id.return_value = sample_product
        context = ToolContext(request_id="test-request")
        await get_product_tool.run(GetProductInput(product_id=sample_product.id), context)
        mock_product_service.get_by_id.assert_awaited_once_with(sample_product.id)

    @pytest.mark.asyncio
    async def test_returns_correct_output(
        self, get_product_tool, mock_product_service, sample_product
    ):
        mock_product_service.get_by_id.return_value = sample_product
        context = ToolContext(request_id="test-request")
        output = await get_product_tool.run(GetProductInput(product_id=sample_product.id), context)
        assert isinstance(output, GetProductOutput)
        assert output.product.id == sample_product.id
        assert output.product.catalog_id == sample_product.catalog_id
        assert output.product.sku == sample_product.sku
        assert output.product.name == sample_product.name
        assert output.product.description == sample_product.description
        assert output.product.manufacturer == sample_product.manufacturer
        assert output.product.unit == sample_product.unit
        assert output.product.currency == sample_product.currency
        assert output.product.list_price == sample_product.list_price
        assert output.product.is_active == sample_product.is_active

    @pytest.mark.asyncio
    async def test_registry_execute_success(self, mock_product_service, sample_product):
        mock_product_service.get_by_id.return_value = sample_product
        registry = ToolRegistry()
        registry.register(GetProductTool(mock_product_service))
        context = ToolContext(request_id="test-registry-request")
        result = await registry.execute(
            "catalog.get_product",
            {"product_id": str(sample_product.id)},
            context,
        )
        assert result.success is True
        assert result.tool == "catalog.get_product"
        assert result.error is None
        assert result.data is not None
        assert result.data.product.id == sample_product.id
        assert result.meta.request_id == "test-registry-request"

    @pytest.mark.asyncio
    async def test_service_resource_not_found_error(self, mock_product_service, sample_product):
        mock_product_service.get_by_id.side_effect = ResourceNotFoundError(
            "Product not found", details={"product_id": str(sample_product.id)}
        )
        registry = ToolRegistry()
        registry.register(GetProductTool(mock_product_service))
        context = ToolContext(request_id="test-request")
        result = await registry.execute(
            "catalog.get_product",
            {"product_id": str(sample_product.id)},
            context,
        )
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "RESOURCE_NOT_FOUND"
        assert result.error.message == "Product not found"
        assert result.error.details == {"product_id": str(sample_product.id)}
