from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.schemas.validators import normalize_uppercase, strip_optional_text


class ProductCreate(BaseModel):
    catalog_id: UUID
    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=2, max_length=250)
    description: str | None = Field(
        default=None,
        max_length=10000,
    )
    manufacturer: str | None = Field(
        default=None,
        max_length=200,
    )
    unit: str = Field(default="piece", min_length=1, max_length=50)
    currency: str = Field(default="TRY", min_length=3, max_length=3)
    list_price: Decimal | None = Field(
        default=None,
        ge=Decimal("0"),
        max_digits=14,
        decimal_places=2,
    )
    is_active: bool = True

    @field_validator(
        "sku",
        "name",
        "description",
        "manufacturer",
        "unit",
    )
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return strip_optional_text(value)

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        return normalize_uppercase(value)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return normalize_uppercase(value)


class ProductRead(BaseModel):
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
    created_at: datetime
    updated_at: datetime
