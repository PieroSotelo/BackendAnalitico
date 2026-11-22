"""SQL Server data access for sales, stock, and movement analytics."""

from decimal import Decimal
from typing import Any

from app.database.sqlserver import close_sql_connection, get_sql_connection


class OperationsRepository:
    """Reads module-level operational aggregates from SQL Server."""

    async def get_monthly_sales_summary(self, months: int) -> list[dict[str, Any]]:
        query = """
            SELECT
                CONVERT(char(7), so.sale_order_date, 126) AS period,
                COUNT(DISTINCT so.id) AS order_count,
                SUM(so.total) AS sales_total
            FROM sale_order AS so
            WHERE so.sale_order_date >= DATEADD(MONTH, -?, SYSUTCDATETIME())
            GROUP BY CONVERT(char(7), so.sale_order_date, 126)
            ORDER BY period
        """
        connection = None
        try:
            connection = get_sql_connection()
            cursor = connection.cursor()
            cursor.execute(query, [months])
            return [
                {
                    "period": str(row.period).strip(),
                    "order_count": int(row.order_count or 0),
                    "sales_total": float(Decimal(row.sales_total or 0)),
                }
                for row in cursor.fetchall()
            ]
        finally:
            close_sql_connection(connection)

    async def get_payment_method_summary(self, months: int) -> list[dict[str, Any]]:
        query = """
            SELECT
                COALESCE(NULLIF(LTRIM(RTRIM(so.payment_method)), ''), 'NA') AS payment_method,
                COUNT(DISTINCT so.id) AS order_count,
                SUM(so.total) AS sales_total
            FROM sale_order AS so
            WHERE so.sale_order_date >= DATEADD(MONTH, -?, SYSUTCDATETIME())
            GROUP BY COALESCE(NULLIF(LTRIM(RTRIM(so.payment_method)), ''), 'NA')
            ORDER BY order_count DESC, payment_method
        """
        connection = None
        try:
            connection = get_sql_connection()
            cursor = connection.cursor()
            cursor.execute(query, [months])
            return [
                {
                    "payment_method": str(row.payment_method).strip(),
                    "order_count": int(row.order_count or 0),
                    "sales_total": float(Decimal(row.sales_total or 0)),
                }
                for row in cursor.fetchall()
            ]
        finally:
            close_sql_connection(connection)

    async def get_stock_warehouse_summary(self) -> list[dict[str, Any]]:
        query = """
            SELECT
                LTRIM(RTRIM(s.warehouse_id)) AS warehouse_id,
                COUNT(DISTINCT s.product_id) AS product_count,
                SUM(s.quantity) AS total_quantity
            FROM stock AS s
            WHERE s.status = 'A'
            GROUP BY LTRIM(RTRIM(s.warehouse_id))
            ORDER BY total_quantity DESC, warehouse_id
        """
        connection = None
        try:
            connection = get_sql_connection()
            cursor = connection.cursor()
            cursor.execute(query)
            return [
                {
                    "warehouse_id": str(row.warehouse_id).strip(),
                    "product_count": int(row.product_count or 0),
                    "total_quantity": int(row.total_quantity or 0),
                }
                for row in cursor.fetchall()
            ]
        finally:
            close_sql_connection(connection)

    async def get_movement_type_summary(self) -> list[dict[str, Any]]:
        query = """
            SELECT
                LTRIM(RTRIM(sm.movement_type)) AS movement_type,
                COUNT(*) AS movement_count,
                SUM(sm.quantity) AS total_quantity
            FROM stock_movement AS sm
            GROUP BY LTRIM(RTRIM(sm.movement_type))
            ORDER BY movement_type
        """
        connection = None
        try:
            connection = get_sql_connection()
            cursor = connection.cursor()
            cursor.execute(query)
            return [
                {
                    "movement_type": str(row.movement_type).strip(),
                    "movement_count": int(row.movement_count or 0),
                    "total_quantity": int(row.total_quantity or 0),
                }
                for row in cursor.fetchall()
            ]
        finally:
            close_sql_connection(connection)
