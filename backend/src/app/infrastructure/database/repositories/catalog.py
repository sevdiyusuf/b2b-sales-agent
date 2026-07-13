from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.catalog import Catalog
from app.models.catalog import CatalogModel
from app.repositories.catalog_repository import CatalogRepository


def catalog_model_to_entity(model: CatalogModel) -> Catalog:
    return Catalog(
        id=model.id,
        name=model.name,
        slug=model.slug,
        description=model.description,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class SqlAlchemyCatalogRepository(CatalogRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, catalog: Catalog) -> Catalog:
        model = CatalogModel(
            id=catalog.id,
            name=catalog.name,
            slug=catalog.slug,
            description=catalog.description,
        )

        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)

        return catalog_model_to_entity(model)

    async def get_by_id(self, catalog_id: UUID) -> Catalog | None:
        model = await self.session.get(CatalogModel, catalog_id)

        if model is None:
            return None

        return catalog_model_to_entity(model)

    async def get_by_slug(self, slug: str) -> Catalog | None:
        statement = select(CatalogModel).where(CatalogModel.slug == slug)

        result = await self.session.execute(statement)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return catalog_model_to_entity(model)

    async def list_all(self) -> list[Catalog]:
        statement = select(CatalogModel).order_by(CatalogModel.name.asc())

        result = await self.session.execute(statement)

        return [catalog_model_to_entity(model) for model in result.scalars().all()]
