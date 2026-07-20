from app.domain.entities.catalog import Catalog
from app.domain.entities.product import Product
from app.tools.catalog._models import CatalogToolItem, ProductToolItem


def catalog_to_tool_item(catalog: Catalog) -> CatalogToolItem:
    return CatalogToolItem(
        id=catalog.id,
        name=catalog.name,
        slug=catalog.slug,
        description=catalog.description,
    )


def product_to_tool_item(product: Product) -> ProductToolItem:
    return ProductToolItem(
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
    )
