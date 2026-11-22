"""Analytics service for dashboard indicators backed by SQL Server."""

from app.models.operations_model import (
    MonthlySalesSummary,
    MovementTypeSummary,
    PaymentMethodSummary,
    StockWarehouseSummary,
)
from app.repositories.operations_repository import OperationsRepository


class OperationsAnalyticsService:
    """Coordinates sales, stock, and movement analytics queries."""

    def __init__(self, repository: OperationsRepository) -> None:
        self.repository = repository

    async def get_monthly_sales_summary(self, months: int) -> list[MonthlySalesSummary]:
        records = await self.repository.get_monthly_sales_summary(months)
        return [MonthlySalesSummary.model_validate(record) for record in records]

    async def get_payment_method_summary(self, months: int) -> list[PaymentMethodSummary]:
        records = await self.repository.get_payment_method_summary(months)
        return [PaymentMethodSummary.model_validate(record) for record in records]

    async def get_stock_warehouse_summary(self) -> list[StockWarehouseSummary]:
        records = await self.repository.get_stock_warehouse_summary()
        return [StockWarehouseSummary.model_validate(record) for record in records]

    async def get_movement_type_summary(self) -> list[MovementTypeSummary]:
        records = await self.repository.get_movement_type_summary()
        return [MovementTypeSummary.model_validate(record) for record in records]
