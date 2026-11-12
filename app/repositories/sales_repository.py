"""SQL Server data access for sales analytics."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from app.database.sqlserver import close_sql_connection, get_sql_connection


class SalesRepository:
    """Reads order details and sale orders from SQL Server."""

    async def get_product_sales_summary(
        self,
        product_id: str | None = None,
        status: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Aggregates sales with parameterized SQL filters."""
        query = """
            SELECT
                od.product_id,
                COUNT(DISTINCT so.id) AS order_count,
                SUM(od.quantity) AS units_sold,
                SUM(od.sub_total) AS sales_total,
                MIN(so.sale_order_date) AS first_sale_date,
                MAX(so.sale_order_date) AS last_sale_date
            FROM order_details AS od
            INNER JOIN sale_order AS so ON so.id = od.sale_order_id
            WHERE (? IS NULL OR od.product_id = ?)
              AND (? IS NULL OR so.status = ?)
              AND (? IS NULL OR so.sale_order_date >= ?)
              AND (? IS NULL OR so.sale_order_date < ?)
            GROUP BY od.product_id
            ORDER BY sales_total DESC, od.product_id
        """
        params = [
            product_id,
            product_id,
            status,
            status,
            date_from,
            date_from,
            date_to,
            date_to,
        ]
        connection = None
        try:
            connection = get_sql_connection()
            cursor = connection.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [
                {
                    "product_id": str(row.product_id).strip(),
                    "order_count": int(row.order_count or 0),
                    "units_sold": float(Decimal(row.units_sold or 0)),
                    "sales_total": float(Decimal(row.sales_total or 0)),
                    "first_sale_date": row.first_sale_date,
                    "last_sale_date": row.last_sale_date,
                }
                for row in rows
            ]
        finally:
            close_sql_connection(connection)
