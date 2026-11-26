"""Unit tests for supplier HTTP routes."""

import unittest
from unittest.mock import AsyncMock, MagicMock

from app.models.supplier_model import (
    SupplierCompletenessSummary,
    SupplierContactCoverageSummary,
    SupplierContactsSummary,
    SupplierProvinceSummary,
    SupplierRegionSummary,
    SupplierResponse,
    GeographicLocationResponse,
)
from app.routes.supplier_router import (
    get_completeness_summary,
    get_contact_coverage_summary,
    get_contacts_summary,
    get_province_summary,
    get_region_summary,
    get_suppliers,
)


class TestSupplierRoutes(unittest.IsolatedAsyncioTestCase):
    """Test suite validating supplier analytics router endpoints."""

    async def test_get_region_summary(self) -> None:
        """Validates that get_region_summary delegates to service."""
        mock_service = MagicMock()
        mock_service.get_region_distribution = AsyncMock(
            return_value=[
                SupplierRegionSummary(region="Ica", supplier_count=7)
            ]
        )
        response = await get_region_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].region, "Ica")

    async def test_get_contacts_summary(self) -> None:
        """Validates contacts summary distribution."""
        mock_service = MagicMock()
        mock_service.get_contacts_distribution = AsyncMock(
            return_value=[
                SupplierContactsSummary(contacts_count=2, supplier_count=4)
            ]
        )
        response = await get_contacts_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].contacts_count, 2)

    async def test_get_suppliers(self) -> None:
        """Validates that get_suppliers returns matching records."""
        mock_service = MagicMock()
        mock_service.get_suppliers = AsyncMock(
            return_value=[
                SupplierResponse(
                    _id="999988887777666655554444",
                    commercial_name="Agro Import",
                    ruc="20123456789",
                    location=GeographicLocationResponse(
                        region="Lima", province="Lima"
                    ),
                    contacts=[],
                )
            ]
        )
        response = await get_suppliers(
            ruc="20123456789", commercial_name="Agro", service=mock_service
        )
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].commercial_name, "Agro Import")

    async def test_get_contact_coverage_summary(self) -> None:
        """Validates contact coverage summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_contact_coverage_summary = AsyncMock(
            return_value=[
                SupplierContactCoverageSummary(
                    contact_status="telefono_y_correo", supplier_count=5
                )
            ]
        )
        response = await get_contact_coverage_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].contact_status, "telefono_y_correo")

    async def test_get_province_summary(self) -> None:
        """Validates province summary endpoint without filters."""
        mock_service = MagicMock()
        mock_service.get_province_summary = AsyncMock(
            return_value=[
                SupplierProvinceSummary(province="Chincha", supplier_count=3)
            ]
        )
        response = await get_province_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].province, "Chincha")
        mock_service.get_province_summary.assert_awaited_once_with(
            region=None, province=None, min_suppliers=None
        )

    async def test_get_province_summary_with_filters(self) -> None:
        """Validates province summary endpoint with dynamic filters."""
        mock_service = MagicMock()
        mock_service.get_province_summary = AsyncMock(
            return_value=[
                SupplierProvinceSummary(province="Cañete", supplier_count=5)
            ]
        )
        response = await get_province_summary(
            region="  Lima  ",
            province="Cañete",
            min_suppliers=2,
            service=mock_service,
        )
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].province, "Cañete")
        self.assertEqual(response[0].supplier_count, 5)
        mock_service.get_province_summary.assert_awaited_once_with(
            region="Lima", province="Cañete", min_suppliers=2
        )

    async def test_get_completeness_summary(self) -> None:
        """Validates profile completeness summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_completeness_summary = AsyncMock(
            return_value=[
                SupplierCompletenessSummary(
                    profile_status="completo", supplier_count=8
                )
            ]
        )
        response = await get_completeness_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].profile_status, "completo")


if __name__ == "__main__":
    unittest.main()
