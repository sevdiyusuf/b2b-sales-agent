from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import (
    get_product_service,
    get_request_id,
)
from app.application.services.product_service import ProductService
from app.domain.entities.product import Product
from app.schemas.common import ApiResponse, ResponseMeta
from app.schemas.product import ProductCreate, ProductRead

router = APIRouter(prefix="/products", tags=["products"])

ProductServiceDependency = Annotated[
    ProductService,
    Depends(get_product_service),
]

RequestIdDependency = Annotated[
    str,
    Depends(get_request_id),
]


def to_product_read(product: Product) -> ProductRead:
    if product.created_at is None or product.updated_at is None:
        raise RuntimeError("Persisted product timestamps are missing.")

    return ProductRead(
        id=product.id,
        catalog_id=product.catalog_id,
        sku=product.sku,
        name=product.name,
        description=product.description,
        manufacturer=product.manufacturer,
        unit=product.unit,
        currency=product.currency,
        list_price=product.list_price,
        is_active=product.is_active,
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


@router.post(
    "",
    response_model=ApiResponse[ProductRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_product(
    payload: ProductCreate,
    service: ProductServiceDependency,
    request_id: RequestIdDependency,
) -> ApiResponse[ProductRead]:
    product = await service.create(payload)

    return ApiResponse[ProductRead](
        data=to_product_read(product),
        meta=ResponseMeta(request_id=request_id),
    )


@router.get(
    "",
    response_model=ApiResponse[list[ProductRead]],
)
async def list_products(
    service: ProductServiceDependency,
    request_id: RequestIdDependency,
    catalog_id: UUID | None = None,
    active_only: Annotated[bool, Query()] = True,
) -> ApiResponse[list[ProductRead]]:
    products = await service.list_all(
        catalog_id=catalog_id,
        active_only=active_only,
    )

    return ApiResponse[list[ProductRead]](
        data=[to_product_read(product) for product in products],
        meta=ResponseMeta(request_id=request_id),
    )


@router.get(
    "/{product_id}",
    response_model=ApiResponse[ProductRead],
)
async def get_product(
    product_id: UUID,
    service: ProductServiceDependency,
    request_id: RequestIdDependency,
) -> ApiResponse[ProductRead]:
    product = await service.get_by_id(product_id)

    return ApiResponse[ProductRead](
        data=to_product_read(product),
        meta=ResponseMeta(request_id=request_id),
    )
