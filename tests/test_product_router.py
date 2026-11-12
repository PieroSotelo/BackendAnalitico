"""Unit tests for product HTTP routes."""

from datetime import datetime, timezone
import unittest
from unittest.mock import AsyncMock, MagicMock

from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategoryResponse,
    ProductCategorySummary,
    ProductExpirationSummary,
    ProductInventorySummary,
    ProductPriceRangeSummary,
    ProductSupplierResponse,
    ProductSupplierSummary,
)
from app.models.sales_model import ProductSalesSummary
from app.routes.product_router import (
    get_category_summary,
    get_expiration_summary,
    get_expiring_products,
    get_inventory_summary,
    get_price_range_summary,
    get_supplier_summary,
    get_sales_summary,
)


class TestProductRoutes(unittest.IsolatedAsyncioTestCase):
    """Test suite validating product analytics router endpoints."""

    async def test_get_category_summary(self) -> None:
        """Validates that get_category_summary delegates to service."""
        mock_service = MagicMock()
        mock_service.get_category_summary = AsyncMock(
            return_value=[
                ProductCategorySummary(
                    category_name="Fertilizantes",
                    product_count=12,
                    average_unit_price=45.5,
                )
            ]
        )
        response = await get_category_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].category_name, "Fertilizantes")

    async def test_get_expiring_products(self) -> None:
        """Validates that get_expiring_products queries within window."""
        mock_service = MagicMock()
        exp_date = datetime.now(timezone.utc)
        mock_service.get_products_expiring_soon = AsyncMock(
            return_value=[
                ExpiringProductResponse(
                    _id="111122223333444455556666",
                    name="Pesticide A",
                    media_unit="L",
                    unit_price=25.0,
                    quantity=10,
                    expiration_date=exp_date,
                    state="A",
                    category=ProductCategoryResponse(name="General"),
                    supplier=ProductSupplierResponse(
                        commercial_name="Agro Supplier", ruc="20123456789"
                    ),
                )
            ]
        )
        response = await get_expiring_products(
            days_ahead=30, service=mock_service
        )
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].name, "Pesticide A")

    async def test_get_supplier_summary(self) -> None:
        """Validates supplier summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_supplier_summary = AsyncMock(
            return_value=[
                ProductSupplierSummary(
                    supplier_commercial_name="Agro Corp",
                    supplier_ruc="20999999999",
                    product_count=4,
                    average_unit_price=60.0,
                    products=["Prod 1", "Prod 2"],
                )
            ]
        )
        response = await get_supplier_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].supplier_commercial_name, "Agro Corp")

    async def test_get_price_range_summary(self) -> None:
        """Validates price range summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_price_range_summary = AsyncMock(
            return_value=[
                ProductPriceRangeSummary(
                    price_range="0-49.99", product_count=15
                )
            ]
        )
        response = await get_price_range_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].price_range, "0-49.99")

    async def test_get_inventory_summary(self) -> None:
        """Validates inventory summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_inventory_summary = AsyncMock(
            return_value=[
                ProductInventorySummary(
                    state="A",
                    product_count=20,
                    total_quantity=500,
                    average_quantity=25.0,
                )
            ]
        )
        response = await get_inventory_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].state, "A")

    async def test_get_expiration_summary(self) -> None:
        """Validates expiration summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_expiration_summary = AsyncMock(
            return_value=[
                ProductExpirationSummary(status="vigente", product_count=18)
            ]
        )
        response = await get_expiration_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].status, "vigente")

    async def test_get_sales_summary_applies_filters(self) -> None:
        """Validates that sales filters reach the SQL analytics service."""
        mock_service = MagicMock()
        mock_service.get_product_sales_summary = AsyncMock(
            return_value=[
                ProductSalesSummary(
                    product_id="product-1",
                    order_count=2,
                    units_sold=5,
                    sales_total=125,
                )
            ]
        )
        response = await get_sales_summary(
            product_id=" product-1 ",
            status="a",
            date_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
            date_to=datetime(2026, 2, 1, tzinfo=timezone.utc),
            service=mock_service,
        )
        mock_service.get_product_sales_summary.assert_awaited_once()
        self.assertEqual(response[0].sales_total, 125)


if __name__ == "__main__":
    unittest.main()
