from datetime import datetime
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from app.domain.entities.product import Product
from app.infrastructure.database.repositories.product import SqlAlchemyProductRepository
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def mock_session():
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def product_repository(mock_session):
    return SqlAlchemyProductRepository(session=mock_session)


class TestSqlAlchemyProductRepositorySearch:
    @pytest.mark.asyncio
    async def test_calls_session_execute(self, product_repository, mock_session):
        # Setup mock SQLAlchemy Result
        mock_result = Mock()
        mock_scalars = Mock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        await product_repository.search(query="test")
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_converts_models_to_entities(self, product_repository, mock_session):
        catalog_id = uuid4()
        product_id = uuid4()
        now = datetime.now()

        # Create a mock ProductModel with all required attributes
        mock_product_model = Mock()
        mock_product_model.id = product_id
        mock_product_model.catalog_id = catalog_id
        mock_product_model.sku = "TEST"
        mock_product_model.name = "Test Product"
        mock_product_model.description = None
        mock_product_model.manufacturer = None
        mock_product_model.unit = "piece"
        mock_product_model.currency = "TRY"
        mock_product_model.list_price = None
        mock_product_model.is_active = True
        mock_product_model.created_at = now
        mock_product_model.updated_at = now

        # Setup mock SQLAlchemy Result
        mock_result = Mock()
        mock_scalars = Mock()
        mock_scalars.all.return_value = [mock_product_model]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        result = await product_repository.search(query="test")
        assert len(result) == 1
        assert isinstance(result[0], Product)

    @pytest.mark.asyncio
    async def test_empty_result_returns_empty_list(self, product_repository, mock_session):
        # Setup mock SQLAlchemy Result
        mock_result = Mock()
        mock_scalars = Mock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        result = await product_repository.search(query="nonexistent")
        assert result == []

    @pytest.mark.asyncio
    async def test_filters_and_limit_accepted(self, product_repository, mock_session):
        catalog_id = uuid4()

        # Setup mock SQLAlchemy Result
        mock_result = Mock()
        mock_scalars = Mock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        await product_repository.search(
            query="test",
            catalog_id=catalog_id,
            manufacturer="Test",
            active_only=False,
            limit=50,
        )
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_no_commit_operation(self, product_repository, mock_session):
        # Setup mock SQLAlchemy Result
        mock_result = Mock()
        mock_scalars = Mock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        await product_repository.search(query="test")
        mock_session.commit.assert_not_awaited()
