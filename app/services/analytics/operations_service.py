"""Analytics service for dashboard indicators backed by SQL Server."""

from decimal import Decimal
from typing import Any

from app.config.constants import UNKNOWN_PAYMENT_METHOD
from app.models.operations_model import (
    MonthlySalesSummary,
    MovementTypeSummary,
    PaymentMethodSummary,
    StockWarehouseSummary,
)
from app.repositories.sqlserver.operations_repository import OperationsRepository


def _group_payment_methods(records: list[dict[str, Any]]) -> list[PaymentMethodSummary]:
    """Groups raw sales by normalized payment method."""
    grouped: dict[str, tuple[set[object], Decimal]] = {}
    for record in records:
        payment_method = str(record["payment_method"] or "").strip()
        payment_method = payment_method or UNKNOWN_PAYMENT_METHOD
        orders, sales_total = grouped.setdefault(
            payment_method, (set(), Decimal(0))
        )
        orders.add(record["order_id"])
        grouped[payment_method] = (
            orders,
            sales_total + Decimal(record["total"] or 0),
        )

    ordered = sorted(
        grouped.items(),
        key=lambda item: (-len(item[1][0]), item[0]),
    )
    return [
        PaymentMethodSummary(
            payment_method=method,
            order_count=len(orders),
            sales_total=float(sales_total),
        )
        for method, (orders, sales_total) in ordered
    ]


class OperationsAnalyticsService:
    """Calculates dashboard indicators from raw SQL Server records."""

    def __init__(self, repository: OperationsRepository) -> None:
        """Initializes the service with its data-access dependency.

        Args:
            repository: SQL Server repository providing source records.
        """
        self.repository = repository

    async def get_monthly_sales_summary(self, months: int) -> list[MonthlySalesSummary]:
        """Groups sales orders by month and totals their amounts.

        Args:
            months: Number of recent months to include.

        Returns:
            list[MonthlySalesSummary]: Monthly order counts and sales totals.
        """
        records = await self.repository.get_sales_records(months)
        grouped: dict[str, tuple[set[object], Decimal]] = {}
        for record in records:
            period = record["sale_date"].strftime("%Y-%m")
            orders, sales_total = grouped.setdefault(period, (set(), Decimal(0)))
            orders.add(record["order_id"])
            grouped[period] = (orders, sales_total + Decimal(record["total"] or 0))

        return [
            MonthlySalesSummary(
                period=period,
                order_count=len(orders),
                sales_total=float(sales_total),
            )
            for period, (orders, sales_total) in sorted(grouped.items())
        ]

    async def get_payment_method_summary(self, months: int) -> list[PaymentMethodSummary]:
        """Groups sales by payment method and totals their amounts.

        Args:
            months: Number of recent months to include.

        Returns:
            list[PaymentMethodSummary]: Counts and sales totals by method.
        """
        records = await self.repository.get_sales_records(months)
        return _group_payment_methods(records)

    async def get_stock_warehouse_summary(self) -> list[StockWarehouseSummary]:
        """Groups active stock rows by warehouse.

        Returns:
            list[StockWarehouseSummary]: Product counts and quantity by warehouse.
        """
        records = await self.repository.get_stock_records()
        grouped: dict[str, tuple[set[object], Decimal]] = {}
        for record in records:
            warehouse_id = str(record["warehouse_id"]).strip()
            products, quantity = grouped.setdefault(
                warehouse_id, (set(), Decimal(0))
            )
            if record["product_id"] is not None:
                products.add(record["product_id"])
            if record["quantity"] is not None:
                quantity += Decimal(record["quantity"])
            grouped[warehouse_id] = (products, quantity)

        ordered = sorted(
            grouped.items(), key=lambda item: (-item[1][1], item[0])
        )
        return [
            StockWarehouseSummary(
                warehouse_id=warehouse_id,
                product_count=len(products),
                total_quantity=int(quantity),
            )
            for warehouse_id, (products, quantity) in ordered
        ]

    async def get_movement_type_summary(self) -> list[MovementTypeSummary]:
        """Groups stock movement rows by movement type.

        Returns:
            list[MovementTypeSummary]: Counts and quantities by movement type.
        """
        records = await self.repository.get_movement_records()
        grouped: dict[str, tuple[int, Decimal]] = {}
        for record in records:
            movement_type = str(record["movement_type"]).strip()
            count, quantity = grouped.get(movement_type, (0, Decimal(0)))
            count += 1
            if record["quantity"] is not None:
                quantity += Decimal(record["quantity"])
            grouped[movement_type] = (count, quantity)

        return [
            MovementTypeSummary(
                movement_type=movement_type,
                movement_count=count,
                total_quantity=int(quantity),
            )
            for movement_type, (count, quantity) in sorted(grouped.items())
        ]
