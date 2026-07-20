from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.domain.entities.product import Product
from app.tools.catalog import SearchProductsInput, SearchProductsOutput, SearchProductsTool
from app.tools.context import ToolContext
from app.tools.registry import ToolRegistry


@pytest.fixture
def mock_product_service():
    return AsyncMock()


@pytest.fixture
def search_products_tool(mock_product_service):
    return SearchProductsTool(mock_product_service)


@pytest.fixture
def sample_products():
    catalog_id = uuid4()
    return [
        Product(
            id=uuid4(),
            catalog_id=catalog_id,
            sku="TEST-001",
            name="Test Product 1",
            description="Test Description 1",
            manufacturer="Test Manufacturer",
            unit="piece",
            currency="TRY",
            list_price=Decimal("125.50"),
            is_active=True,
        ),
        Product(
            id=uuid4(),
            catalog_id=catalog_id,
            sku="TEST-002",
            name="Test Product 2",
            description=None,
            manufacturer=None,
            unit="piece",
            currency="TRY",
            list_price=None,
            is_active=False,
        ),
    ]


class TestSearchProductsTool:
    def test_tool_name_correct(self):
        assert SearchProductsTool.name == "catalog.search_products"

    @pytest.mark.asyncio
    async def test_service_search_called_with_correct_params(
        self, search_products_tool, mock_product_service
    ):
        catalog_id = uuid4()
        input_data = SearchProductsInput(
            query="test query",
            catalog_id=catalog_id,
            manufacturer="Test Manufacturer",
            active_only=False,
            limit=50,
        )
        context = ToolContext(request_id="test-request")
        await search_products_tool.run(input_data, context)
        mock_product_service.search.assert_awaited_once_with(
            query="test query",
            catalog_id=catalog_id,
            manufacturer="Test Manufacturer",
            active_only=False,
            limit=50,
        )

    @pytest.mark.asyncio
    async def test_returns_correct_output_with_items(
        self, search_products_tool, mock_product_service, sample_products
    ):
        mock_product_service.search.return_value = sample_products
        input_data = SearchProductsInput(query="test")
        context = ToolContext(request_id="test-request")
        output = await search_products_tool.run(input_data, context)
        assert isinstance(output, SearchProductsOutput)
        assert len(output.items) == 2
        assert output.count == 2
        assert output.query == "test"
        for idx, product in enumerate(sample_products):
            assert output.items[idx].id == product.id
            assert output.items[idx].catalog_id == product.catalog_id
            assert output.items[idx].sku == product.sku
            assert output.items[idx].name == product.name
            assert output.items[idx].description == product.description
            assert output.items[idx].manufacturer == product.manufacturer
            assert output.items[idx].unit == product.unit
            assert output.items[idx].currency == product.currency
            assert output.items[idx].list_price == product.list_price
            assert output.items[idx].is_active == product.is_active

    @pytest.mark.asyncio
    async def test_returns_empty_list(self, search_products_tool, mock_product_service):
        mock_product_service.search.return_value = []
        input_data = SearchProductsInput(query="test")
        context = ToolContext(request_id="test-request")
        output = await search_products_tool.run(input_data, context)
        assert output.items == []
        assert output.count == 0

    @pytest.mark.asyncio
    async def test_registry_execute_success(self, mock_product_service, sample_products):
        mock_product_service.search.return_value = sample_products
        registry = ToolRegistry()
        registry.register(SearchProductsTool(mock_product_service))
        context = ToolContext(request_id="test-registry-request")
        result = await registry.execute("catalog.search_products", {"query": "test"}, context)
        assert result.success is True
        assert result.tool == "catalog.search_products"
        assert result.error is None
        assert result.data is not None
        assert result.meta.request_id == "test-registry-request"
        assert len(result.data.items) == 2

    @pytest.mark.asyncio
    async def test_pydantic_validation_error(self, mock_product_service):
        registry = ToolRegistry()
        registry.register(SearchProductsTool(mock_product_service))
        context = ToolContext(request_id="test-request")
        # Test empty query
        result = await registry.execute("catalog.search_products", {"query": ""}, context)
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "TOOL_INPUT_VALIDATION_ERROR"
        # Test limit 0
        result = await registry.execute(
            "catalog.search_products", {"query": "test", "limit": 0}, context
        )
        assert result.success is False
        assert result.error.code == "TOOL_INPUT_VALIDATION_ERROR"
        # Test limit 101
        result = await registry.execute(
            "catalog.search_products", {"query": "test", "limit": 101}, context
        )
        assert result.success is False
        assert result.error.code == "TOOL_INPUT_VALIDATION_ERROR"
        mock_product_service.search.assert_not_called()

    @pytest.mark.asyncio
    async def test_service_business_rule_error(self, mock_product_service):
        mock_product_service.search.side_effect = BusinessRuleError("Test rule error")
        registry = ToolRegistry()
        registry.register(SearchProductsTool(mock_product_service))
        context = ToolContext(request_id="test-request")
        result = await registry.execute("catalog.search_products", {"query": "test"}, context)
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "BUSINESS_RULE_VIOLATION"
        assert result.error.message == "Test rule error"

    @pytest.mark.asyncio
    async def test_service_resource_not_found_error(self, mock_product_service):
        catalog_id = uuid4()
        mock_product_service.search.side_effect = ResourceNotFoundError(
            "Catalog not found", details={"catalog_id": str(catalog_id)}
        )
        registry = ToolRegistry()
        registry.register(SearchProductsTool(mock_product_service))
        context = ToolContext(request_id="test-request")
        result = await registry.execute(
            "catalog.search_products",
            {"query": "test", "catalog_id": str(catalog_id)},
            context,
        )
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "RESOURCE_NOT_FOUND"
        assert result.error.message == "Catalog not found"
        assert result.error.details == {"catalog_id": str(catalog_id)}
