"""Consultas de ventas almacenadas en SQL Server."""

import re
from datetime import date
from typing import Any

import pyodbc

from app.config.settings import get_settings


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?$")


def _safe_identifier(value: str, setting_name: str) -> str:
    """Valida identificadores configurables antes de interpolarlos en SQL."""

    if not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"{setting_name} contiene un identificador SQL no valido.")
    return value


class SalesRepository:
    """Obtiene la venta agregada de productos desde SQL Server."""

    def __init__(self, connection: pyodbc.Connection) -> None:
        self.connection = connection

    def get_top_product(self, month: date) -> dict[str, Any] | None:
        """Devuelve el producto con mayor cantidad vendida en el mes."""

        settings = get_settings()
        order_table = _safe_identifier(
            settings.sql_sales_order_table, "SQL_SALES_ORDER_TABLE"
        )
        detail_table = _safe_identifier(
            settings.sql_sales_detail_table, "SQL_SALES_DETAIL_TABLE"
        )
        product_column = _safe_identifier(
            settings.sql_sales_product_column, "SQL_SALES_PRODUCT_COLUMN"
        )
        quantity_column = _safe_identifier(
            settings.sql_sales_quantity_column, "SQL_SALES_QUANTITY_COLUMN"
        )
        date_column = _safe_identifier(
            settings.sql_sales_date_column, "SQL_SALES_DATE_COLUMN"
        )
        query = f"""
            SELECT TOP 1
                CAST([{product_column}] AS varchar(255)) AS product_id,
                SUM(CAST(od.[{quantity_column}] AS decimal(18, 2))) AS total_quantity,
                COUNT_BIG(*) AS sales_count
            FROM {detail_table} AS od
            INNER JOIN {order_table} AS so ON so.id = od.sale_order_id
            WHERE so.[{date_column}] >= ?
              AND so.[{date_column}] < DATEADD(month, 1, ?)
              AND so.status = 'A'
            GROUP BY od.[{product_column}]
            ORDER BY SUM(CAST(od.[{quantity_column}] AS decimal(18, 2))) DESC,
                     CAST(od.[{product_column}] AS varchar(255)) ASC
        """
        cursor = self.connection.cursor()
        cursor.execute(query, month, month)
        row = cursor.fetchone()
        if row is None:
            return None
        return {
            # CHAR(24) puede devolver espacios de relleno desde SQL Server.
            "product_id": str(row.product_id).strip(),
            "total_quantity": float(row.total_quantity),
            "sales_count": int(row.sales_count),
        }
