"""HTTP route for product sales analytics."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.sqlserver import SqlServerConnectionError
from app.models.sales_model import ProductSalesSummary
from app.repositories.sqlserver.sales_repository import SalesRepository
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
    product_id: ProductIdQuery = None,
    status: SaleStatusQuery = None,
    date_from: DateFromQuery = None,
    date_to: DateToQuery = None,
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
