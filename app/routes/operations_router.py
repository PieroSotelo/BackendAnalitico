"""HTTP endpoints for transactional module dashboard analytics."""

from collections.abc import Awaitable
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query

from app.config.constants import (
    DEFAULT_ANALYTICS_MONTHS,
    MAX_ANALYTICS_MONTHS,
    MIN_ANALYTICS_MONTHS,
)
from app.database.sqlserver import SqlServerConnectionError
from app.models.operations_model import (
    MonthlySalesSummary,
    MovementTypeSummary,
    PaymentMethodSummary,
    StockWarehouseSummary,
)
from app.repositories.sqlserver.operations_repository import OperationsRepository
from app.services.analytics.operations_service import OperationsAnalyticsService

router = APIRouter(tags=["Dashboard Analytics"])
T = TypeVar("T")


async def _run_sqlserver_request(request: Awaitable[T]) -> T:
    """Converts SQL Server connection failures to an HTTP service error."""
    try:
        return await request
    except SqlServerConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def get_operations_service() -> OperationsAnalyticsService:
    """Builds the SQL Server analytics service.

    Returns:
        OperationsAnalyticsService: Service connected to the SQL Server repository.
    """
    return OperationsAnalyticsService(OperationsRepository())


@router.get(
    "/sales/analytics/monthly-summary",
    response_model=list[MonthlySalesSummary],
    summary="Resumen mensual de ventas",
)
async def get_monthly_sales_summary(
    months: Annotated[
        int, Query(ge=MIN_ANALYTICS_MONTHS, le=MAX_ANALYTICS_MONTHS)
    ] = DEFAULT_ANALYTICS_MONTHS,
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[MonthlySalesSummary]:
    """Returns monthly sales counts and totals for the requested window.

    Args:
        months: Number of recent calendar months to include in the summary.
        service: Operations analytics service dependency.

    Returns:
        list[MonthlySalesSummary]: Monthly sales counts and revenue totals.
    """
    return await _run_sqlserver_request(service.get_monthly_sales_summary(months))


@router.get(
    "/sales/analytics/payment-method-summary",
    response_model=list[PaymentMethodSummary],
    summary="Resumen de ventas por método de pago",
)
async def get_payment_method_summary(
    months: Annotated[
        int, Query(ge=MIN_ANALYTICS_MONTHS, le=MAX_ANALYTICS_MONTHS)
    ] = DEFAULT_ANALYTICS_MONTHS,
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[PaymentMethodSummary]:
    """Returns sales counts and totals grouped by payment method.

    Args:
        months: Number of recent calendar months to include in the summary.
        service: Operations analytics service dependency.

    Returns:
        list[PaymentMethodSummary]: Sales metrics aggregated per payment method.
    """
    return await _run_sqlserver_request(service.get_payment_method_summary(months))


@router.get(
    "/stocks/analytics/warehouse-summary",
    response_model=list[StockWarehouseSummary],
    summary="Resumen de inventario por almacén",
)
async def get_stock_warehouse_summary(
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[StockWarehouseSummary]:
    """Returns active inventory totals grouped by warehouse.

    Args:
        service: Operations analytics service dependency.

    Returns:
        list[StockWarehouseSummary]: Product counts and stock quantities by warehouse.
    """
    return await _run_sqlserver_request(service.get_stock_warehouse_summary())


@router.get(
    "/stock-movements/analytics/type-summary",
    response_model=list[MovementTypeSummary],
    summary="Resumen de movimientos por tipo",
)
async def get_movement_type_summary(
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[MovementTypeSummary]:
    """Returns stock movement counts and totals grouped by movement type.

    Args:
        service: Operations analytics service dependency.

    Returns:
        list[MovementTypeSummary]: Movement counts and quantities per type.
    """
    return await _run_sqlserver_request(service.get_movement_type_summary())
