from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDTimestampMixin

if TYPE_CHECKING:
    from app.models.catalog import CatalogModel


class ProductModel(UUIDTimestampMixin, Base):
    __tablename__ = "products"

    __table_args__ = (
        UniqueConstraint(
            "catalog_id",
            "sku",
            name="uq_products_catalog_id_sku",
        ),
        Index(
            "ix_products_catalog_id_name",
            "catalog_id",
            "name",
        ),
    )

    catalog_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "catalogs.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    sku: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    manufacturer: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        index=True,
    )

    unit: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="piece",
        server_default="piece",
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="TRY",
        server_default="TRY",
    )

    list_price: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    catalog: Mapped["CatalogModel"] = relationship(
        back_populates="products",
    )
