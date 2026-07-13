from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4


@dataclass(frozen=True, slots=True)
class Product:
    catalog_id: UUID
    sku: str
    name: str
    description: str | None = None
    manufacturer: str | None = None
    unit: str = "piece"
    currency: str = "TRY"
    list_price: Decimal | None = None
    is_active: bool = True
    id: UUID = field(default_factory=uuid4)
    created_at: datetime | None = None
    updated_at: datetime | None = None
