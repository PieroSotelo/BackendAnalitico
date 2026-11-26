"""Tests for SQL Server-backed transactional dashboard analytics."""

import unittest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException

from app.database.sqlserver import SqlServerConnectionError
from app.models.operations_model import (
    MonthlySalesSummary,
    MovementTypeSummary,
    PaymentMethodSummary,
    StockWarehouseSummary,
)
from app.main import app
from app.repositories.sqlserver.operations_repository import OperationsRepository
from app.routes.operations_router import (
    get_monthly_sales_summary,
    get_movement_type_summary,
    get_payment_method_summary,
    get_stock_warehouse_summary,
)
from app.services.analytics.operations_service import OperationsAnalyticsService


class TestOperationsAnalyticsService(unittest.IsolatedAsyncioTestCase):
    async def test_validates_sales_aggregates(self) -> None:
        repository = MagicMock()
        repository.get_sales_records = AsyncMock(
            return_value=[
                {
                    "order_id": 1,
                    "sale_date": datetime(2026, 1, 5),
                    "total": 10.25,
                    "payment_method": "EF",
                },
                {
                    "order_id": 2,
                    "sale_date": datetime(2026, 1, 10),
                    "total": 20,
                    "payment_method": "EF",
                },
                {
                    "order_id": 3,
                    "sale_date": datetime(2026, 1, 15),
                    "total": 5,
                    "payment_method": " ",
                },
            ]
        )
        service = OperationsAnalyticsService(repository)

        monthly = await service.get_monthly_sales_summary(12)
        methods = await service.get_payment_method_summary(12)

        self.assertEqual(
            monthly,
            [MonthlySalesSummary(period="2026-01", order_count=3, sales_total=35.25)],
        )
        self.assertEqual(
            methods,
            [
                PaymentMethodSummary(
                    payment_method="EF", order_count=2, sales_total=30.25
                ),
                PaymentMethodSummary(
                    payment_method="NA", order_count=1, sales_total=5
                ),
            ],
        )
        self.assertEqual(repository.get_sales_records.await_count, 2)
        repository.get_sales_records.assert_awaited_with(12)

    async def test_validates_stock_and_movement_aggregates(self) -> None:
        repository = MagicMock()
        repository.get_stock_records = AsyncMock(
            return_value=[
                {"warehouse_id": "warehouse-1", "product_id": "p1", "quantity": 8},
                {"warehouse_id": "warehouse-1", "product_id": "p1", "quantity": 4},
                {"warehouse_id": "warehouse-1", "product_id": "p2", "quantity": 8},
                {"warehouse_id": "warehouse-2", "product_id": "p3", "quantity": 7},
            ]
        )
        repository.get_movement_records = AsyncMock(
            return_value=[
                {"movement_type": "E", "quantity": 4},
                {"movement_type": "E", "quantity": 4},
            ]
        )
        service = OperationsAnalyticsService(repository)

        stock = await service.get_stock_warehouse_summary()
        movements = await service.get_movement_type_summary()

        self.assertEqual(
            stock,
            [
                StockWarehouseSummary(
                    warehouse_id="warehouse-1", product_count=2, total_quantity=20
                ),
                StockWarehouseSummary(
                    warehouse_id="warehouse-2", product_count=1, total_quantity=7
                ),
            ],
        )
        self.assertEqual(
            movements,
            [MovementTypeSummary(movement_type="E", movement_count=2, total_quantity=8)],
        )


class TestOperationsAnalyticsRoutes(unittest.IsolatedAsyncioTestCase):
    async def test_routes_delegate_to_service(self) -> None:
        service = MagicMock()
        service.get_monthly_sales_summary = AsyncMock(return_value=[])
        service.get_payment_method_summary = AsyncMock(return_value=[])
        service.get_stock_warehouse_summary = AsyncMock(return_value=[])
        service.get_movement_type_summary = AsyncMock(return_value=[])

        await get_monthly_sales_summary(months=6, service=service)
        await get_payment_method_summary(months=6, service=service)
        await get_stock_warehouse_summary(service=service)
        await get_movement_type_summary(service=service)

        service.get_monthly_sales_summary.assert_awaited_once_with(6)
        service.get_payment_method_summary.assert_awaited_once_with(6)
        service.get_stock_warehouse_summary.assert_awaited_once()
        service.get_movement_type_summary.assert_awaited_once()

    async def test_returns_service_unavailable_when_sql_server_cannot_connect(self) -> None:
        service = MagicMock()
        service.get_stock_warehouse_summary = AsyncMock(
            side_effect=SqlServerConnectionError("offline")
        )

        with self.assertRaises(HTTPException) as raised:
            await get_stock_warehouse_summary(service=service)

        self.assertEqual(raised.exception.status_code, 503)


class TestOperationsAnalyticsOpenApi(unittest.TestCase):
    def test_dashboard_endpoints_are_registered_and_sales_window_is_bounded(self) -> None:
        paths = app.openapi()["paths"]
        expected_paths = [
            "/sales/analytics/monthly-summary",
            "/sales/analytics/payment-method-summary",
            "/stocks/analytics/warehouse-summary",
            "/stock-movements/analytics/type-summary",
        ]
        for path in expected_paths:
            with self.subTest(path=path):
                self.assertIn(path, paths)

        months_parameter = next(
            parameter
            for parameter in paths["/sales/analytics/monthly-summary"]["get"]["parameters"]
            if parameter["name"] == "months"
        )
        self.assertEqual(months_parameter["schema"]["minimum"], 1)
        self.assertEqual(months_parameter["schema"]["maximum"], 60)


class TestOperationsRepository(unittest.IsolatedAsyncioTestCase):
    @patch("app.database.sqlserver.close_sql_connection")
    @patch("app.database.sqlserver.get_sql_connection")
    async def test_sales_records_use_month_parameter_without_aggregation(
        self, get_connection: MagicMock, close_connection: MagicMock
    ) -> None:
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            MagicMock(
                order_id=7,
                sale_date=datetime(2026, 1, 1),
                total=12.5,
                payment_method="EF",
            )
        ]
        connection = MagicMock()
        connection.cursor.return_value = cursor
        get_connection.return_value = connection

        rows = await OperationsRepository().get_sales_records(12)

        self.assertEqual(
            rows,
            [
                {
                    "order_id": 7,
                    "sale_date": datetime(2026, 1, 1),
                    "total": 12.5,
                    "payment_method": "EF",
                }
            ],
        )
        cursor.execute.assert_called_once()
        self.assertEqual(cursor.execute.call_args.args[1], [12])
        query = cursor.execute.call_args.args[0]
        self.assertNotIn("COUNT(", query.upper())
        self.assertNotIn("SUM(", query.upper())
        self.assertNotIn("GROUP BY", query.upper())
        close_connection.assert_called_once_with(connection)
