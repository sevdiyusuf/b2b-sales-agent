from collections.abc import Callable

from fastapi import Request

from app.application.services.catalog_service import CatalogService
from app.application.services.product_service import ProductService
from app.application.unit_of_work import UnitOfWork
from app.infrastructure.database.session import async_session_factory
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork


def get_request_id(request: Request) -> str:
    """Return the request ID assigned by middleware."""

    return getattr(request.state, "request_id", "unknown")


def get_uow_factory() -> Callable[[], UnitOfWork]:
    return lambda: SqlAlchemyUnitOfWork(async_session_factory)


def get_catalog_service() -> CatalogService:
    return CatalogService(get_uow_factory())


def get_product_service() -> ProductService:
    return ProductService(get_uow_factory())
