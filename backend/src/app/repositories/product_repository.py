from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.product import Product


class ProductRepository(ABC):
    @abstractmethod
    async def add(self, product: Product) -> Product:
        raise NotImplementedError

    @abstractmethod
    async def get_by_id(self, product_id: UUID) -> Product | None:
        raise NotImplementedError

    @abstractmethod
    async def get_by_catalog_and_sku(
        self,
        catalog_id: UUID,
        sku: str,
    ) -> Product | None:
        raise NotImplementedError

    @abstractmethod
    async def list_all(
        self,
        *,
        catalog_id: UUID | None = None,
        active_only: bool = True,
    ) -> list[Product]:
        raise NotImplementedError

    @abstractmethod
    async def search(
        self,
        *,
        query: str,
        catalog_id: UUID | None = None,
        manufacturer: str | None = None,
        active_only: bool = True,
        limit: int = 10,
    ) -> list[Product]:
        raise NotImplementedError
