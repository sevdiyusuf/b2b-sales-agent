from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class CatalogToolItem(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str | None


class ProductToolItem(BaseModel):
    id: UUID
    catalog_id: UUID
    sku: str
    name: str
    description: str | None
    manufacturer: str | None
    unit: str
    currency: str
    list_price: Decimal | None
    is_active: bool
