from collections.abc import Callable
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.application.unit_of_work import UnitOfWork
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ResourceNotFoundError,
)
from app.domain.entities.product import Product
from app.schemas.product import ProductCreate

UnitOfWorkFactory = Callable[[], UnitOfWork]


class ProductService:
    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self.uow_factory = uow_factory

    async def create(self, data: ProductCreate) -> Product:
        async with self.uow_factory() as uow:
            catalog = await uow.catalogs.get_by_id(data.catalog_id)

            if catalog is None:
                raise ResourceNotFoundError(
                    "Catalog was not found.",
                    details={"catalog_id": str(data.catalog_id)},
                )

            existing = await uow.products.get_by_catalog_and_sku(
                data.catalog_id,
                data.sku,
            )

            if existing is not None:
                raise ConflictError(
                    (f"Product SKU '{data.sku}' already exists in this catalog."),
                    details={
                        "catalog_id": str(data.catalog_id),
                        "sku": data.sku,
                    },
                )

            product = Product(
                catalog_id=data.catalog_id,
                sku=data.sku,
                name=data.name,
                description=data.description,
                manufacturer=data.manufacturer,
                unit=data.unit,
                currency=data.currency,
                list_price=data.list_price,
                is_active=data.is_active,
            )

            try:
                created = await uow.products.add(product)
                await uow.commit()
            except IntegrityError as exception:
                await uow.rollback()
                raise ConflictError(
                    "A product with the same unique values already exists."
                ) from exception

            return created

    async def get_by_id(self, product_id: UUID) -> Product:
        async with self.uow_factory() as uow:
            product = await uow.products.get_by_id(product_id)

            if product is None:
                raise ResourceNotFoundError(
                    "Product was not found.",
                    details={"product_id": str(product_id)},
                )

            return product

    async def list_all(
        self,
        *,
        catalog_id: UUID | None = None,
        active_only: bool = True,
    ) -> list[Product]:
        async with self.uow_factory() as uow:
            if catalog_id is not None:
                catalog = await uow.catalogs.get_by_id(catalog_id)

                if catalog is None:
                    raise ResourceNotFoundError(
                        "Catalog was not found.",
                        details={"catalog_id": str(catalog_id)},
                    )

            return await uow.products.list_all(
                catalog_id=catalog_id,
                active_only=active_only,
            )

    async def search(
        self,
        *,
        query: str,
        catalog_id: UUID | None = None,
        manufacturer: str | None = None,
        active_only: bool = True,
        limit: int = 10,
    ) -> list[Product]:
        # Validate query
        normalized_query = query.strip()
        if not normalized_query:
            raise BusinessRuleError("Search query cannot be empty.")
        if len(normalized_query) > 250:
            raise BusinessRuleError("Search query cannot exceed 250 characters.")

        # Validate manufacturer
        normalized_manufacturer = manufacturer.strip() if manufacturer is not None else None
        if normalized_manufacturer == "":
            normalized_manufacturer = None

        # Validate limit
        if not 1 <= limit <= 100:
            raise BusinessRuleError("Limit must be between 1 and 100.")

        async with self.uow_factory() as uow:
            # Validate catalog exists if provided
            if catalog_id is not None:
                catalog = await uow.catalogs.get_by_id(catalog_id)
                if catalog is None:
                    raise ResourceNotFoundError(
                        "Catalog was not found.",
                        details={"catalog_id": str(catalog_id)},
                    )

            # Execute search (no commit needed for read operation)
            return await uow.products.search(
                query=normalized_query,
                catalog_id=catalog_id,
                manufacturer=normalized_manufacturer,
                active_only=active_only,
                limit=limit,
            )
