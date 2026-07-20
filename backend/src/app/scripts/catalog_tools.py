import argparse
import asyncio
from uuid import uuid4

from app.application.services.catalog_service import CatalogService
from app.application.services.product_service import ProductService
from app.infrastructure.database.session import async_session_factory, engine
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.tools.context import ToolContext
from app.tools.factory import create_tool_registry


async def run_cli() -> int:
    parser = argparse.ArgumentParser(description="Catalog Tools CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # List subcommand
    subparsers.add_parser("list", help="List all catalogs")

    # Search subcommand
    search_parser = subparsers.add_parser("search", help="Search products")
    search_parser.add_argument("query", type=str, help="Search query")
    search_parser.add_argument("--catalog-id", type=str, help="Catalog ID filter (UUID)")
    search_parser.add_argument("--manufacturer", type=str, help="Manufacturer filter")
    search_parser.add_argument(
        "--include-inactive", action="store_true", help="Include inactive products"
    )
    search_parser.add_argument("--limit", type=int, help="Limit number of results")

    # Get subcommand
    get_parser = subparsers.add_parser("get", help="Get product details by ID")
    get_parser.add_argument("product_id", type=str, help="Product ID (UUID)")

    args = parser.parse_args()

    # Create services and registry
    def uow_factory() -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(session_factory=async_session_factory)

    catalog_service = CatalogService(uow_factory=uow_factory)
    product_service = ProductService(uow_factory=uow_factory)
    registry = create_tool_registry(
        catalog_service=catalog_service, product_service=product_service
    )

    request_id = uuid4().hex
    context = ToolContext(request_id=request_id)

    try:
        if args.command == "list":
            result = await registry.execute(
                name="catalog.list_catalogs", input_data={}, context=context
            )
        elif args.command == "search":
            input_data: dict[str, object] = {"query": args.query}
            if args.catalog_id:
                input_data["catalog_id"] = args.catalog_id
            if args.manufacturer:
                input_data["manufacturer"] = args.manufacturer
            if args.include_inactive:
                input_data["active_only"] = False
            if args.limit is not None:
                input_data["limit"] = args.limit
            result = await registry.execute(
                name="catalog.search_products", input_data=input_data, context=context
            )
        elif args.command == "get":
            result = await registry.execute(
                name="catalog.get_product",
                input_data={"product_id": args.product_id},
                context=context,
            )

        print(result.model_dump_json(indent=2))
        return 0 if result.success else 1
    finally:
        await engine.dispose()


def main() -> None:
    raise SystemExit(asyncio.run(run_cli()))


if __name__ == "__main__":
    main()
