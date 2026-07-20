from app.application.services.catalog_service import CatalogService
from app.application.services.product_service import ProductService
from app.tools.catalog import GetProductTool, ListCatalogsTool, SearchProductsTool
from app.tools.registry import ToolRegistry


def create_tool_registry(
    *,
    catalog_service: CatalogService,
    product_service: ProductService,
) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(ListCatalogsTool(catalog_service))
    registry.register(SearchProductsTool(product_service))
    registry.register(GetProductTool(product_service))
    return registry
