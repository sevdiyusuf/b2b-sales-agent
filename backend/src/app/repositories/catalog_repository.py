from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.catalog import Catalog


class CatalogRepository(ABC):
    @abstractmethod
    async def add(self, catalog: Catalog) -> Catalog:
        raise NotImplementedError

    @abstractmethod
    async def get_by_id(self, catalog_id: UUID) -> Catalog | None:
        raise NotImplementedError

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Catalog | None:
        raise NotImplementedError

    @abstractmethod
    async def list_all(self) -> list[Catalog]:
        raise NotImplementedError
