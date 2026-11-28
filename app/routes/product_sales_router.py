"""HTTP route for product sales analytics."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status as http_status

from app.models.sales_model import ProductSalesSummary
from app.repositories.sqlserver.sales_repository import SalesRepository
from app.routes.sqlserver_dependencies import run_sqlserver_request
from app.services.analytics.sales_service import SalesAnalyticsService

MAX_PRODUCT_ID_LENGTH = 24
ProductIdQuery = Annotated[
    str | None,
    Query(min_length=1, max_length=MAX_PRODUCT_ID_LENGTH),
]
SaleStatusQuery = Annotated[
    str | None,
    Query(min_length=1, max_length=1, pattern="^[A-Za-z]$"),
]
DateFromQuery = Annotated[
    datetime | None,
    Query(description="Fecha inicial inclusiva en formato ISO-8601"),
]
DateToQuery = Annotated[
    datetime | None,
    Query(description="Fecha final exclusiva en formato ISO-8601"),
]

router = APIRouter()


def get_sales_service() -> SalesAnalyticsService:
    """Builds the SQL Server sales analytics service."""
    return SalesAnalyticsService(SalesRepository())


def _validate_date_range(
    date_from: datetime | None, date_to: datetime | None
) -> None:
    """Validates that the start date precedes the exclusive end date."""
    if date_from is not None and date_to is not None and date_from >= date_to:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from debe ser menor que date_to.",
        )


async def _run_sales_query(
    service: SalesAnalyticsService,
    product_id: str | None,
    status: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
) -> list[ProductSalesSummary]:
    """Validates date bounds, normalizes filters, and queries SQL Server."""
    _validate_date_range(date_from, date_to)
    request = service.get_product_sales_summary(
        product_id.strip() if product_id else None,
        status.upper() if status else None,
        date_from,
        date_to,
    )
    return await run_sqlserver_request(request)


@router.get(
    "/sales-summary",
    response_model=list[ProductSalesSummary],
    summary="Resumen de ventas por producto",
    description="Agrega order_details y sale_order por producto con filtros opcionales.",
)
async def get_sales_summary(
    product_id: ProductIdQuery = None,
    status: SaleStatusQuery = None,
    date_from: DateFromQuery = None,
    date_to: DateToQuery = None,
    service: SalesAnalyticsService = Depends(get_sales_service),
) -> list[ProductSalesSummary]:
    """Returns SQL Server sales aggregates for products matching optional filters.

    Args:
        product_id: Optional product identifier filter.
        status: Optional single-letter sale status filter.
        date_from: Optional inclusive start datetime filter.
        date_to: Optional exclusive end datetime filter.
        service: Sales analytics service dependency.

    Returns:
        list[ProductSalesSummary]: Aggregated sales metrics per product.
    """
    return await _run_sales_query(service, product_id, status, date_from, date_to)
