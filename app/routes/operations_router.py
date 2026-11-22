"""HTTP endpoints for transactional module dashboard analytics."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.sqlserver import SqlServerConnectionError
from app.models.operations_model import (
    MonthlySalesSummary,
    MovementTypeSummary,
    PaymentMethodSummary,
    StockWarehouseSummary,
)
from app.repositories.operations_repository import OperationsRepository
from app.services.analytics.operations_service import OperationsAnalyticsService

router = APIRouter(tags=["Dashboard Analytics"])


def get_operations_service() -> OperationsAnalyticsService:
    """Builds the SQL Server analytics service."""
    return OperationsAnalyticsService(OperationsRepository())


@router.get(
    "/sales/analytics/monthly-summary",
    response_model=list[MonthlySalesSummary],
    summary="Resumen mensual de ventas",
)
async def get_monthly_sales_summary(
    months: Annotated[int, Query(ge=1, le=60)] = 12,
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[MonthlySalesSummary]:
    try:
        return await service.get_monthly_sales_summary(months)
    except SqlServerConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get(
    "/sales/analytics/payment-method-summary",
    response_model=list[PaymentMethodSummary],
    summary="Resumen de ventas por método de pago",
)
async def get_payment_method_summary(
    months: Annotated[int, Query(ge=1, le=60)] = 12,
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[PaymentMethodSummary]:
    try:
        return await service.get_payment_method_summary(months)
    except SqlServerConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get(
    "/stocks/analytics/warehouse-summary",
    response_model=list[StockWarehouseSummary],
    summary="Resumen de inventario por almacén",
)
async def get_stock_warehouse_summary(
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[StockWarehouseSummary]:
    try:
        return await service.get_stock_warehouse_summary()
    except SqlServerConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get(
    "/stock-movements/analytics/type-summary",
    response_model=list[MovementTypeSummary],
    summary="Resumen de movimientos por tipo",
)
async def get_movement_type_summary(
    service: OperationsAnalyticsService = Depends(get_operations_service),
) -> list[MovementTypeSummary]:
    try:
        return await service.get_movement_type_summary()
    except SqlServerConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
