from unittest.mock import AsyncMock

import pytest
from app.tools.factory import create_tool_registry
from app.tools.registry import ToolRegistry


@pytest.fixture
def mock_catalog_service():
    return AsyncMock()


@pytest.fixture
def mock_product_service():
    return AsyncMock()


class TestCreateToolRegistry:
    def test_returns_new_registry_instance(self, mock_catalog_service, mock_product_service):
        registry = create_tool_registry(
            catalog_service=mock_catalog_service,
            product_service=mock_product_service,
        )
        assert isinstance(registry, ToolRegistry)

    def test_registry_contains_all_three_tools(self, mock_catalog_service, mock_product_service):
        registry = create_tool_registry(
            catalog_service=mock_catalog_service,
            product_service=mock_product_service,
        )
        tool_names = [name for name, _ in registry.list_tools()]
        assert sorted(tool_names) == sorted(
            [
                "catalog.list_catalogs",
                "catalog.search_products",
                "catalog.get_product",
            ]
        )

    def test_registry_list_tools_order(self, mock_catalog_service, mock_product_service):
        registry = create_tool_registry(
            catalog_service=mock_catalog_service,
            product_service=mock_product_service,
        )
        tool_names = [name for name, _ in registry.list_tools()]
        assert tool_names == [
            "catalog.get_product",
            "catalog.list_catalogs",
            "catalog.search_products",
        ]

    def test_independent_registries(self, mock_catalog_service, mock_product_service):
        registry1 = create_tool_registry(
            catalog_service=mock_catalog_service,
            product_service=mock_product_service,
        )
        registry2 = create_tool_registry(
            catalog_service=mock_catalog_service,
            product_service=mock_product_service,
        )
        assert registry1 is not registry2
        # Verify they have same tools but are separate
        assert registry1.list_tools() == registry2.list_tools()

    def test_factory_no_database_dependency(self, mock_catalog_service, mock_product_service):
        # Just verify factory works without any DB setup
        registry = create_tool_registry(
            catalog_service=mock_catalog_service,
            product_service=mock_product_service,
        )
        assert registry is not None
        assert len(registry.list_tools()) == 3
