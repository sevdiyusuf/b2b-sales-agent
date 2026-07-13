from abc import ABC, abstractmethod
from types import TracebackType

from app.repositories.catalog_repository import CatalogRepository
from app.repositories.product_repository import ProductRepository


class UnitOfWork(ABC):
    catalogs: CatalogRepository
    products: ProductRepository

    @abstractmethod
    async def __aenter__(self) -> "UnitOfWork":
        raise NotImplementedError

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def commit(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> None:
        raise NotImplementedError
