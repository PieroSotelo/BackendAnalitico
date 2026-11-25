"""Tests for the person monthly registration analytics endpoint."""

from datetime import datetime, tzinfo
from typing import get_type_hints
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

from pydantic import TypeAdapter, ValidationError

from app.main import app
from app.models.person_model import PersonRegistrationTrend
from app.repositories.person_repository import PersonRepository
from app.routes.person_router import get_registration_trend
from app.services.analytics import person_service
from app.services.analytics.person_service import PersonAnalyticsService

LIMA = ZoneInfo("America/Lima")


class FixedDateTime(datetime):
    """Fixed local time for deterministic calendar-window tests."""

    current: datetime

    @classmethod
    def now(cls, timezone: tzinfo | None = None) -> datetime:
        return cls.current.astimezone(timezone) if timezone else cls.current.replace(tzinfo=None)


class TestPersonRegistrationTrendRoute(unittest.IsolatedAsyncioTestCase):
    """Validates endpoint delegation and the published query constraints."""

    async def test_get_registration_trend(self) -> None:
        mock_service = MagicMock()
        mock_service.get_registration_trend = AsyncMock(
            return_value=PersonRegistrationTrend(
                months=[
                    {
                        "year": 2026,
                        "month": 1,
                        "period": "2026-01",
                        "person_count": 2,
                    }
                ],
                excluded_without_created_date=1,
            )
        )

        response = await get_registration_trend(months=1, service=mock_service)

        self.assertEqual(response.months[0].period, "2026-01")
        self.assertEqual(response.months[0].person_count, 2)
        self.assertEqual(response.excluded_without_created_date, 1)
        mock_service.get_registration_trend.assert_awaited_once_with(1)

    def test_months_rejects_values_outside_allowed_range(self) -> None:
        months_annotation = get_type_hints(
            get_registration_trend, include_extras=True
        )["months"]
        adapter = TypeAdapter(months_annotation)

        for value in (0, 61):
            with self.subTest(months=value):
                with self.assertRaises(ValidationError):
                    adapter.validate_python(value)

        operation = app.openapi()["paths"][
            "/persons/analytics/registration-trend"
        ]["get"]
        months_parameter = next(
            parameter for parameter in operation["parameters"]
            if parameter["name"] == "months"
        )
        self.assertEqual(months_parameter["schema"]["minimum"], 1)
        self.assertEqual(months_parameter["schema"]["maximum"], 60)
        self.assertEqual(months_parameter["schema"]["default"], 12)


class TestPersonRegistrationTrendService(unittest.IsolatedAsyncioTestCase):
    """Validates calendar windows, zero-fill, and chronological output."""

    def setUp(self) -> None:
        self.repository = MagicMock()
        self.repository.get_registration_trend = AsyncMock(
            return_value={
                "months": [
                    {"year": 2026, "month": 4, "person_count": 3},
                    {"year": 2026, "month": 2, "person_count": 1},
                ],
                "excluded_without_created_date": 2,
            }
        )
        self.service = PersonAnalyticsService(self.repository)

    async def test_counts_are_chronological_and_empty_months_are_zero(self) -> None:
        FixedDateTime.current = datetime(2026, 4, 15, 12, tzinfo=LIMA)

        with patch.object(person_service, "datetime", FixedDateTime):
            response = await self.service.get_registration_trend(4)

        self.assertEqual(
            [month.period for month in response.months],
            ["2026-01", "2026-02", "2026-03", "2026-04"],
        )
        self.assertEqual(
            [month.person_count for month in response.months],
            [0, 1, 0, 3],
        )
        self.assertEqual(response.excluded_without_created_date, 2)
        start_date, end_date = self.repository.get_registration_trend.await_args.args
        self.assertEqual(start_date, datetime(2026, 1, 1, tzinfo=LIMA))
        self.assertEqual(end_date, datetime(2026, 5, 1, tzinfo=LIMA))

    async def test_calendar_window_crosses_year_boundary(self) -> None:
        FixedDateTime.current = datetime(2026, 1, 10, 8, tzinfo=LIMA)

        with patch.object(person_service, "datetime", FixedDateTime):
            response = await self.service.get_registration_trend(3)

        self.assertEqual(
            [month.period for month in response.months],
            ["2025-11", "2025-12", "2026-01"],
        )
        start_date, end_date = self.repository.get_registration_trend.await_args.args
        self.assertEqual(start_date, datetime(2025, 11, 1, tzinfo=LIMA))
        self.assertEqual(end_date, datetime(2026, 2, 1, tzinfo=LIMA))


class TestPersonRegistrationTrendRepository(unittest.IsolatedAsyncioTestCase):
    """Validates the Mongo aggregation used for monthly counts."""

    async def asyncSetUp(self) -> None:
        self.repository = PersonRepository.__new__(PersonRepository)
        self.repository.collection = MagicMock()
        self.cursor = MagicMock()
        self.cursor.to_list = AsyncMock(
            return_value=[
                {
                    "months": [
                        {"year": 2026, "month": 1, "person_count": 2},
                        {"year": 2026, "month": 2, "person_count": 1},
                    ],
                    "excluded": [{"count": 3}],
                }
            ]
        )
        self.repository.collection.aggregate.return_value = self.cursor

    async def test_date_boundaries_and_inactive_people_are_not_filtered(self) -> None:
        start_date = datetime(2025, 12, 1, tzinfo=LIMA)
        end_date = datetime(2026, 2, 1, tzinfo=LIMA)

        response = await self.repository.get_registration_trend(start_date, end_date)

        pipeline = self.repository.collection.aggregate.call_args.args[0]
        facets = pipeline[0]["$facet"]
        date_filter = facets["months"][0]["$match"]["$and"]
        self.assertEqual(
            date_filter[0]["created_date"],
            {
                "$gte": start_date,
                "$lt": end_date,
            },
        )
        self.assertEqual(
            date_filter[1]["$expr"],
            {"$eq": [{"$type": "$created_date"}, "date"]},
        )
        self.assertEqual(
            facets["months"][1]["$group"]["_id"]["$dateTrunc"]["timezone"],
            "America/Lima",
        )
        self.assertNotIn("status", str(pipeline).lower())
        self.assertNotIn("active", str(pipeline).lower())
        self.assertEqual(len(response["months"]), 2)

    async def test_missing_null_and_invalid_date_types_are_reported(self) -> None:
        start_date = datetime(2026, 1, 1, tzinfo=LIMA)
        end_date = datetime(2026, 2, 1, tzinfo=LIMA)

        response = await self.repository.get_registration_trend(start_date, end_date)

        pipeline = self.repository.collection.aggregate.call_args.args[0]
        excluded_filter = pipeline[0]["$facet"]["excluded"][0]["$match"]["$expr"]
        self.assertEqual(
            excluded_filter,
            {"$ne": [{"$type": "$created_date"}, "date"]},
        )
        self.assertEqual(response["excluded_without_created_date"], 3)


if __name__ == "__main__":
    unittest.main()
