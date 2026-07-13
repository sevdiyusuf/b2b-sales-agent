from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    get_catalog_service,
    get_request_id,
)
from app.application.services.catalog_service import CatalogService
from app.domain.entities.catalog import Catalog
from app.schemas.catalog import CatalogCreate, CatalogRead
from app.schemas.common import ApiResponse, ResponseMeta

router = APIRouter(prefix="/catalogs", tags=["catalogs"])

CatalogServiceDependency = Annotated[
    CatalogService,
    Depends(get_catalog_service),
]

RequestIdDependency = Annotated[
    str,
    Depends(get_request_id),
]


def to_catalog_read(catalog: Catalog) -> CatalogRead:
    if catalog.created_at is None or catalog.updated_at is None:
        raise RuntimeError("Persisted catalog timestamps are missing.")

    return CatalogRead(
        id=catalog.id,
        name=catalog.name,
        slug=catalog.slug,
        description=catalog.description,
        created_at=catalog.created_at,
        updated_at=catalog.updated_at,
    )


@router.post(
    "",
    response_model=ApiResponse[CatalogRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_catalog(
    payload: CatalogCreate,
    service: CatalogServiceDependency,
    request_id: RequestIdDependency,
) -> ApiResponse[CatalogRead]:
    catalog = await service.create(payload)

    return ApiResponse[CatalogRead](
        data=to_catalog_read(catalog),
        meta=ResponseMeta(request_id=request_id),
    )


@router.get(
    "",
    response_model=ApiResponse[list[CatalogRead]],
)
async def list_catalogs(
    service: CatalogServiceDependency,
    request_id: RequestIdDependency,
) -> ApiResponse[list[CatalogRead]]:
    catalogs = await service.list_all()

    return ApiResponse[list[CatalogRead]](
        data=[to_catalog_read(catalog) for catalog in catalogs],
        meta=ResponseMeta(request_id=request_id),
    )
