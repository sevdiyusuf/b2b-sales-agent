from uuid import UUID

from pydantic import BaseModel, Field

from app.application.services.product_service import ProductService
from app.tools.base import BaseTool
from app.tools.catalog._mappers import product_to_tool_item
from app.tools.catalog._models import ProductToolItem
from app.tools.context import ToolContext


class SearchProductsInput(BaseModel):
    query: str = Field(min_length=1, max_length=250)
    catalog_id: UUID | None = None
    manufacturer: str | None = None
    active_only: bool = True
    limit: int = Field(default=10, ge=1, le=100)


class SearchProductsOutput(BaseModel):
    items: list[ProductToolItem]
    count: int
    query: str


class SearchProductsTool(BaseTool[SearchProductsInput, SearchProductsOutput]):
    name = "catalog.search_products"
    description = "Ürünleri SKU, ad ve açıklama üzerinden arar."
    input_model = SearchProductsInput
    output_model = SearchProductsOutput

    def __init__(self, product_service: ProductService) -> None:
        self._product_service = product_service

    async def run(
        self,
        validated_input: SearchProductsInput,
        context: ToolContext,
    ) -> SearchProductsOutput:
        products = await self._product_service.search(
            query=validated_input.query,
            catalog_id=validated_input.catalog_id,
            manufacturer=validated_input.manufacturer,
            active_only=validated_input.active_only,
            limit=validated_input.limit,
        )
        items = [product_to_tool_item(p) for p in products]
        return SearchProductsOutput(
            items=items,
            count=len(items),
            query=validated_input.query.strip(),
        )
