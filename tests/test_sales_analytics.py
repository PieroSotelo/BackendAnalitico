"""Tests for sales aggregation in the analytics service."""

import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.repositories.sqlserver.sales_repository import SalesRepository
from app.services.analytics.sales_service import SalesAnalyticsService


class TestSalesAnalyticsService(unittest.IsolatedAsyncioTestCase):
    async def test_groups_detail_rows_and_counts_distinct_orders(self) -> None:
        repository = MagicMock()
        repository.get_product_sales_records = AsyncMock(
            return_value=[
                {
                    "product_id": "p1",
                    "order_id": 1,
                    "quantity": 2,
                    "sub_total": Decimal("10.00"),
                    "sale_date": datetime(2026, 1, 2),
                },
                {
                    "product_id": "p1",
                    "order_id": 1,
                    "quantity": 3,
                    "sub_total": Decimal("15.00"),
                    "sale_date": datetime(2026, 1, 2),
                },
                {
                    "product_id": "p1",
                    "order_id": 2,
                    "quantity": 1,
                    "sub_total": Decimal("5.00"),
                    "sale_date": datetime(2026, 2, 1),
                },
                {
                    "product_id": "p2",
                    "order_id": 3,
                    "quantity": 4,
                    "sub_total": Decimal("40.00"),
                    "sale_date": datetime(2026, 1, 15),
                },
            ]
        )

        result = await SalesAnalyticsService(repository).get_product_sales_summary()

        self.assertEqual(
            [
                (
                    item.product_id,
                    item.order_count,
                    item.units_sold,
                    item.sales_total,
                    item.first_sale_date,
                    item.last_sale_date,
                )
                for item in result
            ],
            [
                ("p2", 1, 4.0, 40.0, datetime(2026, 1, 15), datetime(2026, 1, 15)),
                ("p1", 2, 6.0, 30.0, datetime(2026, 1, 2), datetime(2026, 2, 1)),
            ],
        )


class TestSalesRepository(unittest.IsolatedAsyncioTestCase):
    @patch("app.database.sqlserver.close_sql_connection")
    @patch("app.database.sqlserver.get_sql_connection")
    async def test_returns_raw_rows_without_aggregation(
        self, get_connection: MagicMock, close_connection: MagicMock
    ) -> None:
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            MagicMock(
                product_id=" p1 ",
                order_id=12,
                quantity=2,
                sub_total=Decimal("3.50"),
                sale_order_date=datetime(2026, 1, 1),
            )
        ]
        connection = MagicMock()
        connection.cursor.return_value = cursor
        get_connection.return_value = connection

        records = await SalesRepository().get_product_sales_records(
            product_id="p1"
        )

        self.assertEqual(records[0]["product_id"], "p1")
        self.assertEqual(records[0]["order_id"], 12)
        query = cursor.execute.call_args.args[0]
        self.assertNotIn("COUNT(", query.upper())
        self.assertNotIn("SUM(", query.upper())
        self.assertNotIn("GROUP BY", query.upper())
        close_connection.assert_called_once_with(connection)
