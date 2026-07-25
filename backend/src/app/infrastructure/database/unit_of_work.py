from types import TracebackType

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)

from app.application.unit_of_work import UnitOfWork
from app.infrastructure.database.repositories.catalog import (
    SqlAlchemyCatalogRepository,
)
from app.infrastructure.database.repositories.product import (
    SqlAlchemyProductRepository,
)


class SqlAlchemyUnitOfWork(UnitOfWork):
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self.session_factory = session_factory
        self.session: AsyncSession | None = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self.session = self.session_factory()

        self.catalogs = SqlAlchemyCatalogRepository(self.session)
        self.products = SqlAlchemyProductRepository(self.session)

        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        session = self.session
        if session is None:
            return

        try:
            if exc_type is not None:
                await self.rollback()
        finally:
            await session.close()
            self.session = None

    async def commit(self) -> None:
        if self.session is None:
            raise RuntimeError("Unit of Work has not been entered.")

        await self.session.commit()

    async def rollback(self) -> None:
        if self.session is not None:
            await self.session.rollback()
