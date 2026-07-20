from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from app.application.services.product_service import ProductService
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError


@pytest.fixture
def mock_uow():
    uow = AsyncMock()
    uow.__aenter__.return_value = uow
    uow.__aexit__.return_value = None
    uow.catalogs.get_by_id = AsyncMock()
    uow.products.search = AsyncMock()
    uow.commit = AsyncMock()
    return uow


@pytest.fixture
def product_service(mock_uow):
    return ProductService(uow_factory=lambda: mock_uow)


class TestProductServiceSearch:
    @pytest.mark.asyncio
    async def test_valid_query_passed_normalized(self, product_service, mock_uow):
        await product_service.search(query="  test query  ", limit=50)
        mock_uow.products.search.assert_awaited_once_with(
            query="test query",
            catalog_id=None,
            manufacturer=None,
            active_only=True,
            limit=50,
        )

    @pytest.mark.asyncio
    async def test_manufacturer_stripped(self, product_service, mock_uow):
        await product_service.search(query="test", manufacturer="  TestManufacturer  ")
        mock_uow.products.search.assert_awaited_once_with(
            query="test",
            catalog_id=None,
            manufacturer="TestManufacturer",
            active_only=True,
            limit=10,
        )

    @pytest.mark.asyncio
    async def test_empty_manufacturer_becomes_none(self, product_service, mock_uow):
        await product_service.search(query="test", manufacturer="   ")
        mock_uow.products.search.assert_awaited_once_with(
            query="test",
            catalog_id=None,
            manufacturer=None,
            active_only=True,
            limit=10,
        )

    @pytest.mark.asyncio
    async def test_empty_query_raises_error(self, product_service):
        with pytest.raises(BusinessRuleError):
            await product_service.search(query="")

    @pytest.mark.asyncio
    async def test_whitespace_only_query_raises_error(self, product_service):
        with pytest.raises(BusinessRuleError):
            await product_service.search(query="   ")

    @pytest.mark.asyncio
    async def test_too_long_query_raises_error(self, product_service):
        long_query = "a" * 251
        with pytest.raises(BusinessRuleError):
            await product_service.search(query=long_query)

    @pytest.mark.asyncio
    async def test_limit_zero_raises_error(self, product_service):
        with pytest.raises(BusinessRuleError):
            await product_service.search(query="test", limit=0)

    @pytest.mark.asyncio
    async def test_limit_over_100_raises_error(self, product_service):
        with pytest.raises(BusinessRuleError):
            await product_service.search(query="test", limit=101)

    @pytest.mark.asyncio
    async def test_catalog_not_found_raises_error(self, product_service, mock_uow):
        catalog_id = uuid4()
        mock_uow.catalogs.get_by_id.return_value = None
        with pytest.raises(ResourceNotFoundError):
            await product_service.search(query="test", catalog_id=catalog_id)

    @pytest.mark.asyncio
    async def test_valid_catalog_calls_repository_search(self, product_service, mock_uow):
        catalog_id = uuid4()
        dummy_catalog = object()
        mock_uow.catalogs.get_by_id.return_value = dummy_catalog
        await product_service.search(query="test", catalog_id=catalog_id)
        mock_uow.products.search.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_active_only_and_limit_passed(self, product_service, mock_uow):
        await product_service.search(query="test", active_only=False, limit=50)
        mock_uow.products.search.assert_awaited_once_with(
            query="test",
            catalog_id=None,
            manufacturer=None,
            active_only=False,
            limit=50,
        )

    @pytest.mark.asyncio
    async def test_read_operation_no_commit(self, product_service, mock_uow):
        await product_service.search(query="test")
        mock_uow.commit.assert_not_awaited()
