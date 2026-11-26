"""Raw SQL Server records used by operational analytics."""

from typing import Any

from app.config.constants import ACTIVE_STOCK_STATUS
from app.database.sqlserver import fetch_sql_rows


class OperationsRepository:
    """Reads unaggregated operational records from SQL Server."""

    async def get_sales_records(self, months: int) -> list[dict[str, Any]]:
        """Retrieves sales rows inside the requested calendar-month window.

        Args:
            months: Number of recent months to include.

        Returns:
            list[dict[str, Any]]: Sales order fields needed by analytics.
        """
        query = """
            SELECT
                so.id AS order_id,
                so.sale_order_date AS sale_date,
                so.total,
                so.payment_method
            FROM sale_order AS so
            WHERE so.sale_order_date >= DATEADD(MONTH, -?, SYSUTCDATETIME())
        """
        rows = fetch_sql_rows(query, [months])
        return [
            {
                "order_id": row.order_id,
                "sale_date": row.sale_date,
                "total": row.total,
                "payment_method": row.payment_method,
            }
            for row in rows
        ]

    async def get_stock_records(self) -> list[dict[str, Any]]:
        """Retrieves active stock rows for service-level grouping.

        Returns:
            list[dict[str, Any]]: Active stock warehouse, product, and quantity.
        """
        query = """
            SELECT s.warehouse_id, s.product_id, s.quantity
            FROM stock AS s
            WHERE s.status = ?
        """
        rows = fetch_sql_rows(query, [ACTIVE_STOCK_STATUS])
        return [
            {
                "warehouse_id": row.warehouse_id,
                "product_id": row.product_id,
                "quantity": row.quantity,
            }
            for row in rows
        ]

    async def get_movement_records(self) -> list[dict[str, Any]]:
        """Retrieves stock movement rows for service-level grouping.

        Returns:
            list[dict[str, Any]]: Movement type and quantity for each row.
        """
        query = """
            SELECT sm.movement_type, sm.quantity
            FROM stock_movement AS sm
        """
        rows = fetch_sql_rows(query)
        return [
            {"movement_type": row.movement_type, "quantity": row.quantity}
            for row in rows
        ]
