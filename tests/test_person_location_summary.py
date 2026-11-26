"""Tests for person distribution grouped by the district in Ubigeo."""

import unittest
from unittest.mock import AsyncMock, MagicMock

from app.main import app
from app.models.person_model import PersonLocationSummary
from app.routes.person_router import get_location_summary
from app.services.analytics.person_service import PersonAnalyticsService


class TestPersonLocationSummary(unittest.IsolatedAsyncioTestCase):
    """Validates district mapping, fallback counts, ordering, and API contract."""

    def setUp(self) -> None:
        self.repository = MagicMock()
        self.repository.get_all_persons = AsyncMock(return_value=[])
        self.repository.get_all_geographic_codes = AsyncMock(return_value=[])
        self.service = PersonAnalyticsService(self.repository)

    async def test_groups_by_district_from_associated_ubigeo(self) -> None:
        self.repository.get_all_persons.return_value = [
            {"ubigeo_code": "010101"},
            {"ubigeo_code": "020101"},
        ]
        self.repository.get_all_geographic_codes.return_value = [
            {
                "code": "010101",
                "province": "Province A",
                "district": "District One",
            },
            {
                "code": "020101",
                "province": "Province B",
                "district": "District Two",
            },
        ]

        result = await self.service.get_location_summary()

        self.assertEqual(
            [(item.location, item.person_count) for item in result],
            [("District One", 1), ("District Two", 1)],
        )

    async def test_counts_multiple_people_in_same_district(self) -> None:
        self.repository.get_all_persons.return_value = [
            {"ubigeo_code": "010101"},
            {"ubigeo_code": "010102"},
            {"ubigeo_code": "010103"},
        ]
        self.repository.get_all_geographic_codes.return_value = [
            {"code": "010101", "district": "District One"},
            {"code": "010102", "district": "District One"},
            {"code": "010103", "district": "District One"},
        ]

        result = await self.service.get_location_summary()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].location, "District One")
        self.assertEqual(result[0].person_count, 3)

    async def test_missing_ubigeo_and_district_are_counted(self) -> None:
        self.repository.get_all_persons.return_value = [
            {"ubigeo_code": "missing"},
            {"ubigeo_code": "district-absent"},
            {},
        ]
        self.repository.get_all_geographic_codes.return_value = [
            {"code": "district-absent", "province": "Province without district"},
        ]

        result = await self.service.get_location_summary()

        self.assertEqual(
            [(item.location, item.person_count) for item in result],
            [("Sin distrito", 3)],
        )

    async def test_orders_by_count_then_district_name(self) -> None:
        self.repository.get_all_persons.return_value = [
            {"ubigeo_code": code}
            for code in ("a1", "a2", "b1", "b2", "c1", "c2", "c3")
        ]
        self.repository.get_all_geographic_codes.return_value = [
            {"code": "a1", "district": "Zeta"},
            {"code": "a2", "district": "Zeta"},
            {"code": "b1", "district": "Beta"},
            {"code": "b2", "district": "Beta"},
            {"code": "c1", "district": "Alpha"},
            {"code": "c2", "district": "Alpha"},
            {"code": "c3", "district": "Alpha"},
        ]

        result = await self.service.get_location_summary()

        self.assertEqual(
            [(item.location, item.person_count) for item in result],
            [("Alpha", 3), ("Beta", 2), ("Zeta", 2)],
        )

    async def test_route_and_response_schema_remain_compatible(self) -> None:
        mock_service = MagicMock()
        mock_service.get_location_summary = AsyncMock(
            return_value=[
                PersonLocationSummary(location="District One", person_count=4)
            ]
        )

        response = await get_location_summary(service=mock_service)
        operation = app.openapi()["paths"][
            "/persons/analytics/location-summary"
        ]["get"]
        response_schema = app.openapi()["components"]["schemas"][
            "PersonLocationSummary"
        ]

        self.assertEqual(response[0].model_dump(), {
            "location": "District One",
            "person_count": 4,
        })
        self.assertEqual(
            operation["responses"]["200"]["content"]["application/json"]["schema"][
                "items"
            ]["$ref"],
            "#/components/schemas/PersonLocationSummary",
        )
        self.assertEqual(
            set(response_schema["properties"]),
            {"location", "person_count"},
        )
        self.assertIn("distrito", operation["description"].lower())


if __name__ == "__main__":
    unittest.main()
