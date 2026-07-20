from decimal import Decimal
from uuid import uuid4

import pytest
from app.application.services.catalog_service import CatalogService
from app.application.services.product_service import ProductService
from app.core.exceptions import ResourceNotFoundError
from app.domain.entities.catalog import Catalog
from app.domain.entities.product import Product
from app.infrastructure.database.session import async_session_factory
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.schemas.catalog import CatalogCreate
from app.schemas.product import ProductCreate
from app.tools.context import ToolContext
from app.tools.factory import create_tool_registry
from app.tools.registry import ToolRegistry
from app.tools.result import ToolResult

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_product_tools_integration() -> None:
    # 1. Setup test data
    suffix = uuid4().hex[:8]
    catalog_name = f"Test Catalog {suffix}"
    catalog_slug = f"test-catalog-{suffix}"

    # Create services and uow
    def uow_factory() -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(session_factory=async_session_factory)

    catalog_service = CatalogService(uow_factory=uow_factory)
    product_service = ProductService(uow_factory=uow_factory)

    # Create test catalog (main)
    catalog_create = CatalogCreate(
        name=catalog_name,
        slug=catalog_slug,
        description=f"Test Description {suffix}",
    )
    catalog = await catalog_service.create(catalog_create)
    assert isinstance(catalog, Catalog)

    # Create second catalog for catalog filter test
    catalog2_name = f"Second Test Catalog {suffix}"
    catalog2_slug = f"second-test-catalog-{suffix}"
    catalog2_create = CatalogCreate(
        name=catalog2_name,
        slug=catalog2_slug,
        description=f"Second Test Description {suffix}",
    )
    catalog2 = await catalog_service.create(catalog2_create)
    assert isinstance(catalog2, Catalog)

    # Create 4 test products in main catalog
    products: list[Product] = []

    # Product 1: Siemens PLC
    sku1 = f"PLC-{suffix.upper()}"
    product_create1 = ProductCreate(
        catalog_id=catalog.id,
        sku=sku1,
        name="Siemens PLC",
        description="Test PLC",
        manufacturer="Siemens",
        unit="piece",
        currency="EUR",
        list_price="999.99",
        is_active=True,
    )
    products.append(await product_service.create(product_create1))

    # Product 2: Second Siemens product
    sku2 = f"SIEM-{suffix.upper()}"
    product_create2 = ProductCreate(
        catalog_id=catalog.id,
        sku=sku2,
        name=f"Siemens Switch {suffix}",
        description="Test Switch",
        manufacturer="Siemens",
        unit="piece",
        currency="EUR",
        list_price="199.99",
        is_active=True,
    )
    products.append(await product_service.create(product_create2))

    # Product 3: Schneider Electric product
    sku3 = f"SCH-{suffix.upper()}"
    product_create3 = ProductCreate(
        catalog_id=catalog.id,
        sku=sku3,
        name="Schneider Circuit Breaker",
        description="Test Breaker",
        manufacturer="Schneider Electric",
        unit="piece",
        currency="EUR",
        list_price="299.99",
        is_active=True,
    )
    products.append(await product_service.create(product_create3))

    # Product 4: Inactive product
    sku4 = f"INACT-{suffix.upper()}"
    product_create4 = ProductCreate(
        catalog_id=catalog.id,
        sku=sku4,
        name="Inactive Product",
        description="Test Inactive",
        manufacturer="Test Mfg",
        unit="piece",
        currency="EUR",
        list_price="99.99",
        is_active=False,
    )
    products.append(await product_service.create(product_create4))

    # Create a product in second catalog for filter test
    product_catalog2_sku = f"PLC-CAT2-{suffix.upper()}"
    product_catalog2_create = ProductCreate(
        catalog_id=catalog2.id,
        sku=product_catalog2_sku,
        name="Siemens PLC Catalog 2",
        description="Test PLC Catalog 2",
        manufacturer="Siemens",
        unit="piece",
        currency="EUR",
        list_price="888.88",
        is_active=True,
    )
    product_catalog2 = await product_service.create(product_catalog2_create)

    product_ids = {p.id for p in products}

    # 2. Test Tool Registry
    registry = create_tool_registry(
        catalog_service=catalog_service,
        product_service=product_service,
    )
    assert isinstance(registry, ToolRegistry)
    tool_list = registry.list_tools()
    tool_names = {name for name, _ in tool_list}
    assert "catalog.list_catalogs" in tool_names
    assert "catalog.search_products" in tool_names
    assert "catalog.get_product" in tool_names

    request_id = uuid4().hex
    context = ToolContext(request_id=request_id)

    # 3. Test list_catalogs
    list_result: ToolResult = await registry.execute(
        name="catalog.list_catalogs",
        input_data={},
        context=context,
    )
    assert list_result.success is True
    assert list_result.error is None
    assert list_result.meta.request_id == request_id
    assert list_result.data is not None
    assert list_result.data.count == len(list_result.data.items)
    catalog_ids_in_list = {c.id for c in list_result.data.items}
    assert catalog.id in catalog_ids_in_list
    assert catalog2.id in catalog_ids_in_list

    # 4. Test search_products
    # SKU search
    sku_search_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={"query": sku1, "catalog_id": str(catalog.id)},
        context=context,
    )
    assert sku_search_result.success is True
    assert sku_search_result.meta.request_id == request_id
    assert sku_search_result.data.count == len(sku_search_result.data.items)
    sku_found_items = [item for item in sku_search_result.data.items if item.id in product_ids]
    assert len(sku_found_items) >= 1
    sku_found_item = next(item for item in sku_found_items if item.id == products[0].id)
    assert sku_found_item.sku == products[0].sku
    assert sku_found_item.catalog_id == catalog.id

    # Name search
    name_search_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={"query": f"Switch {suffix}", "catalog_id": str(catalog.id)},
        context=context,
    )
    assert name_search_result.success is True
    assert name_search_result.meta.request_id == request_id
    assert name_search_result.data.count == len(name_search_result.data.items)
    name_found_items = [item for item in name_search_result.data.items if item.id in product_ids]
    assert len(name_found_items) >= 1
    assert products[1].id in {item.id for item in name_found_items}

    # Catalog filter test: use main catalog_id, ensure catalog2 product isn't in results
    catalog_filter_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={"query": "Siemens PLC", "catalog_id": str(catalog.id)},
        context=context,
    )
    assert catalog_filter_result.success is True
    assert catalog_filter_result.meta.request_id == request_id
    assert catalog_filter_result.data.count == len(catalog_filter_result.data.items)
    catalog_filter_ids = {item.id for item in catalog_filter_result.data.items}
    assert product_catalog2.id not in catalog_filter_ids
    assert all(item.catalog_id == catalog.id for item in catalog_filter_result.data.items)

    # Manufacturer filter (Siemens)
    manufacturer_search_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={
            "query": "Siemens",
            "catalog_id": str(catalog.id),
            "manufacturer": "Siemens",
        },
        context=context,
    )
    assert manufacturer_search_result.success is True
    assert manufacturer_search_result.meta.request_id == request_id
    assert manufacturer_search_result.data.count == len(manufacturer_search_result.data.items)
    manufacturer_found_ids = {
        item.id for item in manufacturer_search_result.data.items
    } & product_ids
    assert products[0].id in manufacturer_found_ids
    assert products[1].id in manufacturer_found_ids
    assert products[2].id not in manufacturer_found_ids

    # active_only=True (should not have inactive product)
    active_true_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={
            "query": "Inactive",
            "catalog_id": str(catalog.id),
            "active_only": True,
        },
        context=context,
    )
    assert active_true_result.success is True
    assert active_true_result.meta.request_id == request_id
    assert active_true_result.data.count == len(active_true_result.data.items)
    active_true_found = {item.id for item in active_true_result.data.items} & product_ids
    assert products[3].id not in active_true_found

    # active_only=False (should find inactive product)
    active_false_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={
            "query": "Inactive",
            "catalog_id": str(catalog.id),
            "active_only": False,
        },
        context=context,
    )
    assert active_false_result.success is True
    assert active_false_result.meta.request_id == request_id
    assert active_false_result.data.count == len(active_false_result.data.items)
    active_false_found = {item.id for item in active_false_result.data.items} & product_ids
    assert products[3].id in active_false_found

    # Limit=1
    limit_result: ToolResult = await registry.execute(
        name="catalog.search_products",
        input_data={
            "query": "Siemens",
            "catalog_id": str(catalog.id),
            "limit": 1,
        },
        context=context,
    )
    assert limit_result.success is True
    assert limit_result.meta.request_id == request_id
    assert limit_result.data.count == len(limit_result.data.items)
    assert len(limit_result.data.items) <= 1

    # 5. Test get_product
    # Existing product
    get_result: ToolResult = await registry.execute(
        name="catalog.get_product",
        input_data={"product_id": str(products[0].id)},
        context=context,
    )
    assert get_result.success is True
    assert get_result.meta.request_id == request_id
    assert get_result.data.product.id == products[0].id
    assert get_result.data.product.sku == products[0].sku
    assert get_result.data.product.name == products[0].name
    assert get_result.data.product.manufacturer == products[0].manufacturer
    assert get_result.data.product.catalog_id == products[0].catalog_id
    assert get_result.data.product.list_price == Decimal("999.99")

    # Non-existing product
    non_existing_id = uuid4()
    with pytest.raises(ResourceNotFoundError):
        await product_service.get_by_id(non_existing_id)

    not_found_result: ToolResult = await registry.execute(
        name="catalog.get_product",
        input_data={"product_id": str(non_existing_id)},
        context=context,
    )

    assert not_found_result.success is False
    assert not_found_result.data is None
    assert not_found_result.error is not None
    assert not_found_result.error.code == "RESOURCE_NOT_FOUND"
    assert not_found_result.meta.request_id == request_id
    error_text = str(not_found_result.error.model_dump()).lower()
    assert "traceback" not in error_text
    assert "postgresql://" not in error_text
    assert "postgresql+asyncpg://" not in error_text
