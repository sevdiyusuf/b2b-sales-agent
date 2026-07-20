from pydantic import BaseModel

from app.application.services.catalog_service import CatalogService
from app.tools.base import BaseTool
from app.tools.catalog._mappers import catalog_to_tool_item
from app.tools.catalog._models import CatalogToolItem
from app.tools.context import ToolContext


class ListCatalogsInput(BaseModel):
    pass


class ListCatalogsOutput(BaseModel):
    items: list[CatalogToolItem]
    count: int


class ListCatalogsTool(BaseTool[ListCatalogsInput, ListCatalogsOutput]):
    name = "catalog.list_catalogs"
    description = "Sistemde kayıtlı ürün kataloglarını listeler."
    input_model = ListCatalogsInput
    output_model = ListCatalogsOutput

    def __init__(self, catalog_service: CatalogService) -> None:
        self._catalog_service = catalog_service

    async def run(
        self,
        validated_input: ListCatalogsInput,
        context: ToolContext,
    ) -> ListCatalogsOutput:
        catalogs = await self._catalog_service.list_all()
        items = [catalog_to_tool_item(c) for c in catalogs]
        return ListCatalogsOutput(
            items=items,
            count=len(items),
        )
