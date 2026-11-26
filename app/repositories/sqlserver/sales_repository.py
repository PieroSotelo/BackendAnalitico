"""SQL Server data access for sales analytics."""

from datetime import datetime
from typing import Any

from app.database.sqlserver import fetch_sql_rows

PRODUCT_SALES_RECORDS_QUERY = """
    SELECT
        od.product_id,
        so.id AS order_id,
        od.quantity,
        od.sub_total,
        so.sale_order_date
    FROM order_details AS od
    INNER JOIN sale_order AS so ON so.id = od.sale_order_id
    WHERE (? IS NULL OR od.product_id = ?)
      AND (? IS NULL OR so.status = ?)
      AND (? IS NULL OR so.sale_order_date >= ?)
      AND (? IS NULL OR so.sale_order_date < ?)
"""


def _map_sales_record(row: Any) -> dict[str, Any]:
    """Maps one raw SQL Server sales row into a dictionary."""
    return {
        "product_id": str(row.product_id).strip(),
        "order_id": row.order_id,
        "quantity": row.quantity,
        "sub_total": row.sub_total,
        "sale_date": row.sale_order_date,
    }


def _build_sales_params(
    product_id: str | None,
    status: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
) -> list[Any]:
    """Expands optional filters into parameterized query arguments."""
    return [
        product_id,
        product_id,
        status,
        status,
        date_from,
        date_from,
        date_to,
        date_to,
    ]


class SalesRepository:
    """Reads raw order detail and sale order records from SQL Server."""

    async def get_product_sales_records(
        self,
        product_id: str | None = None,
        status: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Queries sales rows with parameterized product, status, and date filters.

        Args:
            product_id: Optional product identifier filter.
            status: Optional exact sale status filter.
            date_from: Optional inclusive lower date bound.
            date_to: Optional exclusive upper date bound.

        Returns:
            list[dict[str, Any]]: Matching raw sales and order-detail fields.
        """
        params = _build_sales_params(product_id, status, date_from, date_to)
        rows = fetch_sql_rows(PRODUCT_SALES_RECORDS_QUERY, params)
        return [_map_sales_record(row) for row in rows]
