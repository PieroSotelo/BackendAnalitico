"""Unit tests for person HTTP routes."""

import unittest
from unittest.mock import AsyncMock, MagicMock

from app.models.person_model import (
    PersonContactSummary,
    PersonDocumentSummary,
    PersonLocationSummary,
    PersonResponse,
    PersonRoleLocationSummary,
    PersonRoleSummary,
)
from app.routes.person_router import (
    get_contact_summary,
    get_document_summary,
    get_location_summary,
    get_persons,
    get_role_location_summary,
    get_role_summary,
)


class TestPersonRoutes(unittest.IsolatedAsyncioTestCase):
    """Test suite validating person analytics router endpoints."""

    async def test_get_role_summary(self) -> None:
        """Validates that get_role_summary delegates to service."""
        mock_service = MagicMock()
        mock_service.get_role_summary = AsyncMock(
            return_value=[PersonRoleSummary(role="Admin", person_count=5)]
        )
        response = await get_role_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].role, "Admin")
        self.assertEqual(response[0].person_count, 5)

    async def test_get_location_summary(self) -> None:
        """Validates that get_location_summary delegates to service."""
        mock_service = MagicMock()
        mock_service.get_location_summary = AsyncMock(
            return_value=[PersonLocationSummary(location="Lima", person_count=10)]
        )
        response = await get_location_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].location, "Lima")

    async def test_get_persons(self) -> None:
        """Validates that get_persons returns matching records."""
        mock_service = MagicMock()
        mock_service.get_persons = AsyncMock(
            return_value=[
                PersonResponse(
                    _id="123456789012345678901234",
                    name="John",
                    last_name="Doe",
                    role="Worker",
                )
            ]
        )
        response = await get_persons(
            document="12345678", name="John", role="Worker", service=mock_service
        )
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].name, "John")

    async def test_get_contact_summary(self) -> None:
        """Validates contact summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_contact_summary = AsyncMock(
            return_value=[
                PersonContactSummary(
                    contact_status="telefono_y_correo", person_count=3
                )
            ]
        )
        response = await get_contact_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].contact_status, "telefono_y_correo")
        mock_service.get_contact_summary.assert_awaited_once_with()

    async def test_get_role_location_summary(self) -> None:
        """Validates role and location summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_role_location_summary = AsyncMock(
            return_value=[
                PersonRoleLocationSummary(
                    role="ADM", location="Lima", person_count=2
                )
            ]
        )
        response = await get_role_location_summary(
            role="ADM", region="Lima", service=mock_service
        )
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].role, "ADM")
        mock_service.get_role_location_summary.assert_awaited_once_with(
            "ADM", "Lima"
        )

    async def test_get_document_summary(self) -> None:
        """Validates document summary endpoint."""
        mock_service = MagicMock()
        mock_service.get_document_summary = AsyncMock(
            return_value=[
                PersonDocumentSummary(
                    document_status="con_documento", person_count=8
                )
            ]
        )
        response = await get_document_summary(service=mock_service)
        self.assertEqual(len(response), 1)
        self.assertEqual(response[0].document_status, "con_documento")


if __name__ == "__main__":
    unittest.main()
