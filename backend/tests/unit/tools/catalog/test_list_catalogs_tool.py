from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from app.domain.entities.catalog import Catalog
from app.tools.catalog import ListCatalogsInput, ListCatalogsOutput, ListCatalogsTool
from app.tools.context import ToolContext
from app.tools.registry import ToolRegistry


@pytest.fixture
def mock_catalog_service():
    return AsyncMock()


@pytest.fixture
def list_catalogs_tool(mock_catalog_service):
    return ListCatalogsTool(mock_catalog_service)


@pytest.fixture
def sample_catalogs():
    return [
        Catalog(
            id=uuid4(),
            name="Test Catalog 1",
            slug="test-catalog-1",
            description="Test Description 1",
        ),
        Catalog(
            id=uuid4(),
            name="Test Catalog 2",
            slug="test-catalog-2",
            description=None,
        ),
    ]


class TestListCatalogsTool:
    def test_tool_name_correct(self):
        assert ListCatalogsTool.name == "catalog.list_catalogs"

    @pytest.mark.asyncio
    async def test_service_list_all_called_once(self, list_catalogs_tool, mock_catalog_service):
        context = ToolContext(request_id="test-request")
        await list_catalogs_tool.run(ListCatalogsInput(), context)
        mock_catalog_service.list_all.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_returns_correct_output_with_items(
        self, list_catalogs_tool, mock_catalog_service, sample_catalogs
    ):
        mock_catalog_service.list_all.return_value = sample_catalogs
        context = ToolContext(request_id="test-request")
        output = await list_catalogs_tool.run(ListCatalogsInput(), context)
        assert isinstance(output, ListCatalogsOutput)
        assert len(output.items) == 2
        assert output.count == 2
        for idx, catalog in enumerate(sample_catalogs):
            assert output.items[idx].id == catalog.id
            assert output.items[idx].name == catalog.name
            assert output.items[idx].slug == catalog.slug
            assert output.items[idx].description == catalog.description

    @pytest.mark.asyncio
    async def test_returns_empty_list(self, list_catalogs_tool, mock_catalog_service):
        mock_catalog_service.list_all.return_value = []
        context = ToolContext(request_id="test-request")
        output = await list_catalogs_tool.run(ListCatalogsInput(), context)
        assert output.items == []
        assert output.count == 0

    @pytest.mark.asyncio
    async def test_registry_execute_success(self, mock_catalog_service, sample_catalogs):
        mock_catalog_service.list_all.return_value = sample_catalogs
        registry = ToolRegistry()
        registry.register(ListCatalogsTool(mock_catalog_service))
        context = ToolContext(request_id="test-registry-request")
        result = await registry.execute("catalog.list_catalogs", {}, context)
        assert result.success is True
        assert result.tool == "catalog.list_catalogs"
        assert result.error is None
        assert result.data is not None
        assert result.meta.request_id == "test-registry-request"
        assert len(result.data.items) == 2
