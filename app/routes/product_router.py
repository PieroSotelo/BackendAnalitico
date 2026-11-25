"""HTTP endpoints for product analytics."""

from typing import Annotated

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.database.sqlserver import SqlServerConnectionError
from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategorySummary,
    ProductExpirationSummary,
    ProductInventorySummary,
    ProductPriceRangeSummary,
    ProductSupplierSummary,
)
from app.models.sales_model import ProductSalesSummary
from app.repositories.product_repository import ProductRepository
from app.repositories.sqlserver.sales_repository import SalesRepository
from app.services.analytics.product_service import (
    DEFAULT_EXPIRATION_DAYS,
    ProductAnalyticsService,
)
from app.services.analytics.sales_service import SalesAnalyticsService

MIN_EXPIRATION_DAYS = 1
MAX_EXPIRATION_DAYS = 3650
MAX_PRODUCT_ID_LENGTH = 24

router = APIRouter(prefix="/products/analytics", tags=["Products"])


def get_product_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> ProductAnalyticsService:
    """Builds the product analytics service using the database dependency.

    Args:
        database: Active MongoDB database connection.

    Returns:
        ProductAnalyticsService: Configured product analytics service instance.
    """
    repository = ProductRepository(database)
    return ProductAnalyticsService(repository)


def get_sales_service() -> SalesAnalyticsService:
    """Builds the SQL Server sales analytics service."""
    return SalesAnalyticsService(SalesRepository())


@router.get(
    "/category-summary",
    response_model=list[ProductCategorySummary],
    summary="Resumen de agroquimicos por categoria",
    description="Agrupa productos por category.name y calcula el precio promedio.",
)
async def get_category_summary(
    service: ProductAnalyticsService = Depends(get_product_service),
) -> list[ProductCategorySummary]:
    """Retrieves distribution of products and average price by category.

    Args:
        service: Injected product analytics service.

    Returns:
        list[ProductCategorySummary]: Category summary indicators.
    """
    return await service.get_category_summary()


@router.get(
    "/expiring-soon",
    response_model=list[ExpiringProductResponse],
    summary="Productos proximos a vencer",
    description="Lista productos cuya expiration_date esta dentro del periodo indicado.",
)
async def get_expiring_products(
    days_ahead: Annotated[
        int,
        Query(
            ge=MIN_EXPIRATION_DAYS,
            le=MAX_EXPIRATION_DAYS,
            description="Dias desde hoy para buscar vencimientos",
        ),
    ] = DEFAULT_EXPIRATION_DAYS,
    service: ProductAnalyticsService = Depends(get_product_service),
) -> list[ExpiringProductResponse]:
    """Retrieves products expiring within the specified number of days.

    Args:
        days_ahead: Window in days to search for expiring products.
        service: Injected product analytics service.

    Returns:
        list[ExpiringProductResponse]: List of expiring products.
    """
    return await service.get_products_expiring_soon(days_ahead)


@router.get(
    "/supplier-summary",
    response_model=list[ProductSupplierSummary],
    summary="Resumen de agroquimicos por proveedor",
    description="Agrupa productos por supplier.commercial_name.",
)
async def get_supplier_summary(
    service: ProductAnalyticsService = Depends(get_product_service),
) -> list[ProductSupplierSummary]:
    """Retrieves distribution of products and average prices by supplier.

    Args:
        service: Injected product analytics service.

    Returns:
        list[ProductSupplierSummary]: Supplier summary indicators.
    """
    return await service.get_supplier_summary()


@router.get(
    "/price-range-summary",
    response_model=list[ProductPriceRangeSummary],
    summary="Resumen de productos por rango de precio",
    description="Agrupa productos por rangos de precio.",
)
async def get_price_range_summary(
    service: ProductAnalyticsService = Depends(get_product_service),
) -> list[ProductPriceRangeSummary]:
    """Retrieves distribution of products across standard price tiers.

    Args:
        service: Injected product analytics service.

    Returns:
        list[ProductPriceRangeSummary]: Price range indicators.
    """
    return await service.get_price_range_summary()


@router.get(
    "/inventory-summary",
    response_model=list[ProductInventorySummary],
    summary="Resumen de inventario por estado",
    description="Agrupa productos por state y calcula cantidades disponibles.",
)
async def get_inventory_summary(
    service: ProductAnalyticsService = Depends(get_product_service),
) -> list[ProductInventorySummary]:
    """Retrieves inventory counts and average quantities grouped by state.

    Args:
        service: Injected product analytics service.

    Returns:
        list[ProductInventorySummary]: Inventory state indicators.
    """
    return await service.get_inventory_summary()


@router.get(
    "/expiration-summary",
    response_model=list[ProductExpirationSummary],
    summary="Resumen de productos por estado de vencimiento",
    description="Resume productos vencidos, vigentes o sin fecha.",
)
async def get_expiration_summary(
    service: ProductAnalyticsService = Depends(get_product_service),
) -> list[ProductExpirationSummary]:
    """Retrieves distribution of products by expiration status.

    Args:
        service: Injected product analytics service.

    Returns:
        list[ProductExpirationSummary]: Expiration status indicators.
    """
    return await service.get_expiration_summary()


@router.get(
    "/sales-summary",
    response_model=list[ProductSalesSummary],
    summary="Resumen de ventas por producto",
    description=(
        "Agrega order_details y sale_order por producto. Permite filtrar "
        "por producto, estado y rango de fechas."
    ),
)
async def get_sales_summary(
    product_id: Annotated[
        str | None,
        Query(min_length=1, max_length=MAX_PRODUCT_ID_LENGTH),
    ] = None,
    status: Annotated[
        str | None,
        Query(min_length=1, max_length=1, pattern="^[A-Za-z]$"),
    ] = None,
    date_from: Annotated[
        datetime | None,
        Query(description="Fecha inicial inclusiva en formato ISO-8601"),
    ] = None,
    date_to: Annotated[
        datetime | None,
        Query(description="Fecha final exclusiva en formato ISO-8601"),
    ] = None,
    service: SalesAnalyticsService = Depends(get_sales_service),
) -> list[ProductSalesSummary]:
    """Returns SQL Server sales aggregates for products."""
    if date_from is not None and date_to is not None and date_from >= date_to:
        raise HTTPException(
            status_code=422,
            detail="date_from debe ser menor que date_to.",
        )
    try:
        return await service.get_product_sales_summary(
            product_id.strip() if product_id else None,
            status.upper() if status else None,
            date_from,
            date_to,
        )
    except SqlServerConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
