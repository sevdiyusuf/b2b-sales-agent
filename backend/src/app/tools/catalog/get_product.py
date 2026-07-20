from uuid import UUID

from pydantic import BaseModel

from app.application.services.product_service import ProductService
from app.tools.base import BaseTool
from app.tools.catalog._mappers import product_to_tool_item
from app.tools.catalog._models import ProductToolItem
from app.tools.context import ToolContext


class GetProductInput(BaseModel):
    product_id: UUID


class GetProductOutput(BaseModel):
    product: ProductToolItem


class GetProductTool(BaseTool[GetProductInput, GetProductOutput]):
    name = "catalog.get_product"
    description = "Ürün ID'si ile tek bir ürünün detaylarını getirir."
    input_model = GetProductInput
    output_model = GetProductOutput

    def __init__(self, product_service: ProductService) -> None:
        self._product_service = product_service

    async def run(
        self,
        validated_input: GetProductInput,
        context: ToolContext,
    ) -> GetProductOutput:
        product = await self._product_service.get_by_id(validated_input.product_id)
        return GetProductOutput(
            product=product_to_tool_item(product),
        )
