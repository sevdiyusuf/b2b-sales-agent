from collections.abc import Callable
from typing import Annotated

from fastapi import Depends

from app.application.services.catalog_service import CatalogService
from app.application.services.product_service import ProductService
from app.application.unit_of_work import UnitOfWork
from app.core.request import get_request_id
from app.infrastructure.database.session import async_session_factory
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork

__all__ = [
    "CatalogServiceDependency",
    "ProductServiceDependency",
    "RequestIdDependency",
    "get_catalog_service",
    "get_product_service",
    "get_request_id",
    "get_uow_factory",
]


def get_uow_factory() -> Callable[[], UnitOfWork]:
    return lambda: SqlAlchemyUnitOfWork(async_session_factory)


def get_catalog_service() -> CatalogService:
    return CatalogService(get_uow_factory())


def get_product_service() -> ProductService:
    return ProductService(get_uow_factory())


RequestIdDependency = Annotated[str, Depends(get_request_id)]

CatalogServiceDependency = Annotated[
    CatalogService,
    Depends(get_catalog_service),
]

ProductServiceDependency = Annotated[
    ProductService,
    Depends(get_product_service),
]
