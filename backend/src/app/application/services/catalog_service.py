from collections.abc import Callable

from sqlalchemy.exc import IntegrityError

from app.application.unit_of_work import UnitOfWork
from app.core.exceptions import ConflictError
from app.domain.entities.catalog import Catalog
from app.schemas.catalog import CatalogCreate

UnitOfWorkFactory = Callable[[], UnitOfWork]


class CatalogService:
    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self.uow_factory = uow_factory

    async def create(self, data: CatalogCreate) -> Catalog:
        async with self.uow_factory() as uow:
            existing = await uow.catalogs.get_by_slug(data.slug)

            if existing is not None:
                raise ConflictError(
                    f"Catalog slug '{data.slug}' already exists.",
                    details={"slug": data.slug},
                )

            catalog = Catalog(
                name=data.name,
                slug=data.slug,
                description=data.description,
            )

            try:
                created = await uow.catalogs.add(catalog)
                await uow.commit()
            except IntegrityError as exception:
                await uow.rollback()
                raise ConflictError(
                    "A catalog with the same unique values already exists."
                ) from exception

            return created

    async def list_all(self) -> list[Catalog]:
        async with self.uow_factory() as uow:
            return await uow.catalogs.list_all()
