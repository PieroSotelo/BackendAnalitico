"""Tests for the person monthly registration analytics endpoint."""

from datetime import datetime, tzinfo
from typing import get_type_hints
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

from pydantic import TypeAdapter, ValidationError

from app.main import app
from app.models.person_model import PersonRegistrationTrend
from app.routes.person_router import get_registration_trend
from app.services.analytics import person_helpers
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
        parameter = next(
            item for item in operation["parameters"] if item["name"] == "months"
        )
        self.assertEqual(parameter["schema"]["minimum"], 1)
        self.assertEqual(parameter["schema"]["maximum"], 60)
        self.assertEqual(parameter["schema"]["default"], 12)


class TestPersonRegistrationTrendService(unittest.IsolatedAsyncioTestCase):
    """Validates calendar windows, zero-fill, and date exclusion behavior."""

    def setUp(self) -> None:
        self.repository = MagicMock()
        self.repository.get_all_persons = AsyncMock(return_value=[])
        self.service = PersonAnalyticsService(self.repository)

    async def test_counts_are_chronological_and_empty_months_are_zero(self) -> None:
        FixedDateTime.current = datetime(2026, 4, 15, 12, tzinfo=LIMA)
        self.repository.get_all_persons.return_value = [
            {"created_date": FixedDateTime(2026, 2, 1, tzinfo=LIMA)},
            {
                "created_date": FixedDateTime(2026, 4, 1, tzinfo=LIMA),
                "status": "I",
            },
            {"created_date": FixedDateTime(2026, 4, 20, tzinfo=LIMA)},
            {"created_date": FixedDateTime(2026, 4, 30, tzinfo=LIMA)},
            {"created_date": None},
            {"created_date": "invalid"},
        ]

        with patch.object(person_helpers, "datetime", FixedDateTime):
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
        self.repository.get_all_persons.assert_awaited_once()

    async def test_calendar_window_crosses_year_and_excludes_end_boundary(self) -> None:
        FixedDateTime.current = datetime(2026, 1, 10, 8, tzinfo=LIMA)
        self.repository.get_all_persons.return_value = [
            {"created_date": FixedDateTime(2025, 11, 1, tzinfo=LIMA)},
            {"created_date": FixedDateTime(2025, 10, 31, 23, 59, tzinfo=LIMA)},
            {"created_date": FixedDateTime(2026, 2, 1, tzinfo=LIMA)},
        ]

        with patch.object(person_helpers, "datetime", FixedDateTime):
            response = await self.service.get_registration_trend(3)

        self.assertEqual(
            [month.period for month in response.months],
            ["2025-11", "2025-12", "2026-01"],
        )
        self.assertEqual(
            [month.person_count for month in response.months],
            [1, 0, 0],
        )
        self.assertEqual(response.excluded_without_created_date, 0)
