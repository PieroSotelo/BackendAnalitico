"""Tests for SQL Server-backed transactional dashboard analytics."""

import unittest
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
from app.repositories.operations_repository import OperationsRepository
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
        repository.get_monthly_sales_summary = AsyncMock(
            return_value=[{"period": "2026-01", "order_count": 3, "sales_total": 125.5}]
        )
        repository.get_payment_method_summary = AsyncMock(
            return_value=[
                {"payment_method": "EF", "order_count": 2, "sales_total": 50.0}
            ]
        )
        service = OperationsAnalyticsService(repository)

        monthly = await service.get_monthly_sales_summary(12)
        methods = await service.get_payment_method_summary(12)

        self.assertEqual(monthly, [MonthlySalesSummary(period="2026-01", order_count=3, sales_total=125.5)])
        self.assertEqual(methods, [PaymentMethodSummary(payment_method="EF", order_count=2, sales_total=50)])
        repository.get_monthly_sales_summary.assert_awaited_once_with(12)
        repository.get_payment_method_summary.assert_awaited_once_with(12)

    async def test_validates_stock_and_movement_aggregates(self) -> None:
        repository = MagicMock()
        repository.get_stock_warehouse_summary = AsyncMock(
            return_value=[
                {"warehouse_id": "warehouse-1", "product_count": 4, "total_quantity": 20}
            ]
        )
        repository.get_movement_type_summary = AsyncMock(
            return_value=[{"movement_type": "E", "movement_count": 2, "total_quantity": 8}]
        )
        service = OperationsAnalyticsService(repository)

        stock = await service.get_stock_warehouse_summary()
        movements = await service.get_movement_type_summary()

        self.assertEqual(
            stock,
            [StockWarehouseSummary(warehouse_id="warehouse-1", product_count=4, total_quantity=20)],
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
    @patch("app.repositories.operations_repository.close_sql_connection")
    @patch("app.repositories.operations_repository.get_sql_connection")
    async def test_monthly_sales_uses_month_parameter_and_maps_rows(
        self, get_connection: MagicMock, close_connection: MagicMock
    ) -> None:
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            MagicMock(period="2026-01", order_count=2, sales_total=12.5)
        ]
        connection = MagicMock()
        connection.cursor.return_value = cursor
        get_connection.return_value = connection

        rows = await OperationsRepository().get_monthly_sales_summary(12)

        self.assertEqual(
            rows,
            [{"period": "2026-01", "order_count": 2, "sales_total": 12.5}],
        )
        cursor.execute.assert_called_once()
        self.assertEqual(cursor.execute.call_args.args[1], [12])
        close_connection.assert_called_once_with(connection)
