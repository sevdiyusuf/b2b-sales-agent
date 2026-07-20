from uuid import UUID

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.product import Product
from app.models.product import ProductModel
from app.repositories.product_repository import ProductRepository


def product_model_to_entity(model: ProductModel) -> Product:
    return Product(
        id=model.id,
        catalog_id=model.catalog_id,
        sku=model.sku,
        name=model.name,
        description=model.description,
        manufacturer=model.manufacturer,
        unit=model.unit,
        currency=model.currency,
        list_price=model.list_price,
        is_active=model.is_active,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class SqlAlchemyProductRepository(ProductRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, product: Product) -> Product:
        model = ProductModel(
            id=product.id,
            catalog_id=product.catalog_id,
            sku=product.sku,
            name=product.name,
            description=product.description,
            manufacturer=product.manufacturer,
            unit=product.unit,
            currency=product.currency,
            list_price=product.list_price,
            is_active=product.is_active,
        )

        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)

        return product_model_to_entity(model)

    async def get_by_id(self, product_id: UUID) -> Product | None:
        model = await self.session.get(ProductModel, product_id)

        if model is None:
            return None

        return product_model_to_entity(model)

    async def get_by_catalog_and_sku(
        self,
        catalog_id: UUID,
        sku: str,
    ) -> Product | None:
        statement = select(ProductModel).where(
            ProductModel.catalog_id == catalog_id,
            ProductModel.sku == sku,
        )

        result = await self.session.execute(statement)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return product_model_to_entity(model)

    async def list_all(
        self,
        *,
        catalog_id: UUID | None = None,
        active_only: bool = True,
    ) -> list[Product]:
        statement = select(ProductModel)

        if catalog_id is not None:
            statement = statement.where(ProductModel.catalog_id == catalog_id)

        if active_only:
            statement = statement.where(ProductModel.is_active.is_(True))

        statement = statement.order_by(
            ProductModel.name.asc(),
            ProductModel.sku.asc(),
        )

        result = await self.session.execute(statement)

        return [product_model_to_entity(model) for model in result.scalars().all()]

    async def search(
        self,
        *,
        query: str,
        catalog_id: UUID | None = None,
        manufacturer: str | None = None,
        active_only: bool = True,
        limit: int = 10,
    ) -> list[Product]:
        statement = select(ProductModel)

        # Search conditions
        search_pattern = f"%{query}%"
        statement = statement.where(
            (ProductModel.sku.ilike(search_pattern))
            | (ProductModel.name.ilike(search_pattern))
            | (ProductModel.description.ilike(search_pattern))
        )

        # Filters
        if catalog_id is not None:
            statement = statement.where(ProductModel.catalog_id == catalog_id)

        if manufacturer is not None:
            statement = statement.where(ProductModel.manufacturer.ilike(f"%{manufacturer}%"))

        if active_only:
            statement = statement.where(ProductModel.is_active.is_(True))

        # Ordering with priority
        statement = statement.order_by(
            case((ProductModel.sku.ilike(query), 1), else_=2),
            case((ProductModel.name.ilike(query), 1), else_=2),
            ProductModel.name.asc(),
            ProductModel.sku.asc(),
        )

        # Limit
        statement = statement.limit(limit)

        result = await self.session.execute(statement)
        return [product_model_to_entity(model) for model in result.scalars().all()]
