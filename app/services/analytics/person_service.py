"""Analytics service for person business metrics and indicators."""

from collections import Counter
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from app.models.person_model import (
    PersonContactSummary,
    PersonDocumentSummary,
    PersonLocationSummary,
    PersonRegistrationMonth,
    PersonRegistrationTrend,
    PersonResponse,
    PersonRoleLocationSummary,
    PersonRoleSummary,
)
from app.repositories.person_repository import PersonRepository
from app.services.analytics.contact_helpers import (
    get_contact_channels,
    has_non_empty_text,
)

DEFAULT_ROLE_NAME = "Sin rol"
DEFAULT_DISTRICT_NAME = "Sin distrito"
DEFAULT_LOCATION_NAME = "Sin ubicacion"
DOC_STATUS_PRESENT = "con_documento"
DOC_STATUS_MISSING = "sin_documento"
CONTACT_STATUS_BOTH = "telefono_y_correo"
CONTACT_STATUS_PHONE = "solo_telefono"
CONTACT_STATUS_EMAIL = "solo_correo"
CONTACT_STATUS_NONE = "sin_contacto"
BUSINESS_TIMEZONE = ZoneInfo("America/Lima")


def _shift_month(value: datetime, offset: int) -> datetime:
    """Returns the first day of a month shifted by offset calendar months."""
    month_index = value.year * 12 + value.month - 1 + offset
    return datetime(
        month_index // 12,
        month_index % 12 + 1,
        1,
        tzinfo=value.tzinfo,
    )


def _classify_person_contact(person: dict[str, Any]) -> str:
    """Classifies a person by the availability of phone and email."""
    has_phone, has_email = get_contact_channels(person)
    if has_phone and has_email:
        return CONTACT_STATUS_BOTH
    if has_phone:
        return CONTACT_STATUS_PHONE
    if has_email:
        return CONTACT_STATUS_EMAIL
    return CONTACT_STATUS_NONE


def _normalize_created_date(raw_date: Any) -> datetime | None:
    """Normalizes a person created_date into the business timezone."""
    if not isinstance(raw_date, datetime):
        return None
    aware = raw_date.replace(tzinfo=timezone.utc) if raw_date.tzinfo is None else raw_date
    return aware.astimezone(BUSINESS_TIMEZONE)


class PersonAnalyticsService:
    """Calculates analytics metrics and indicators for persons."""

    def __init__(self, repository: PersonRepository) -> None:
        """Initializes the service with a person repository.

        Args:
            repository: Person repository instance for data access.
        """
        self.repository = repository

    async def get_persons(
        self,
        document: str | None = None,
        name: str | None = None,
        role: str | None = None,
    ) -> list[PersonResponse]:
        """Queries and validates person records matching criteria.

        Args:
            document: Exact document number filter.
            name: Substring search filter for person name.
            role: Exact role filter.

        Returns:
            list[PersonResponse]: List of validated person models.
        """
        records = await self.repository.get_persons_by_identity(document, name, role)
        return [PersonResponse.model_validate(record) for record in records]

    async def get_role_summary(self) -> list[PersonRoleSummary]:
        """Calculates person count aggregated by role.

        Returns:
            list[PersonRoleSummary]: Summary list of roles and counts.
        """
        persons = await self.repository.get_all_persons()
        role_counter: Counter[str] = Counter()
        for person in persons:
            role_name = person.get("role") or DEFAULT_ROLE_NAME
            role_counter[role_name] += 1

        ordered_roles = sorted(role_counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            PersonRoleSummary(role=role_name, person_count=count)
            for role_name, count in ordered_roles
        ]

    async def get_location_summary(self) -> list[PersonLocationSummary]:
        """Calculates person distribution by district associated with each geographic code.

        Returns:
            list[PersonLocationSummary]: Summary list of locations and counts.
        """
        persons = await self.repository.get_all_persons()
        geographic_records = await self.repository.get_all_geographic_codes()

        location_map = {
            record.get("code"): record.get("district")
            for record in geographic_records
            if record.get("code")
        }

        location_counter: Counter[str] = Counter()
        for person in persons:
            geo_code = person.get("ubigeo_code")
            district = location_map.get(geo_code)
            location_name = district.strip() if isinstance(district, str) else ""
            location_counter[location_name or DEFAULT_DISTRICT_NAME] += 1

        ordered_locations = sorted(location_counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            PersonLocationSummary(location=location_name, person_count=count)
            for location_name, count in ordered_locations
        ]

    async def get_contact_summary(self) -> list[PersonContactSummary]:
        """Calculates person distribution based on contact channel availability."""
        persons = await self.repository.get_all_persons()
        status_counter: Counter[str] = Counter()
        for person in persons:
            status_counter[_classify_person_contact(person)] += 1

        return [
            PersonContactSummary(
                contact_status=status_name,
                person_count=count,
            )
            for status_name, count in sorted(status_counter.items())
        ]

    async def get_role_location_summary(
        self, role: str | None = None, region: str | None = None
    ) -> list[PersonRoleLocationSummary]:
        """Retrieves the role and region distribution for optional filters.

        Args:
            role: Optional exact role filter.
            region: Optional case-insensitive region filter.

        Returns:
            list[PersonRoleLocationSummary]: Grouped role and location counts.
        """
        persons = await self.repository.get_all_persons()
        geographic_records = await self.repository.get_all_geographic_codes()
        region_map = {
            record.get("code"): record.get("region")
            for record in geographic_records
            if record.get("code")
        }
        role_filter = role.strip() if role and role.strip() else None
        region_filter = region.strip().lower() if region and region.strip() else None

        grouped: Counter[tuple[str, str]] = Counter()
        for person in persons:
            person_role = str(person.get("role") or "").strip() or DEFAULT_ROLE_NAME
            if role_filter and person_role != role_filter:
                continue
            raw_region = region_map.get(person.get("ubigeo_code"))
            person_region = str(raw_region).strip() if raw_region else DEFAULT_LOCATION_NAME
            if region_filter and region_filter not in person_region.lower():
                continue
            grouped[(person_role, person_region)] += 1

        ordered = sorted(grouped.items(), key=lambda item: (-item[1], item[0][0], item[0][1]))
        return [
            PersonRoleLocationSummary(role=item_role, location=item_loc, person_count=count)
            for (item_role, item_loc), count in ordered
        ]

    async def get_document_summary(self) -> list[PersonDocumentSummary]:
        """Calculates distribution of persons by identity document presence.

        Returns:
            list[PersonDocumentSummary]: Summary of document status counts.
        """
        persons = await self.repository.get_all_persons()
        document_counter: Counter[str] = Counter()

        for person in persons:
            has_doc = has_non_empty_text(person, "document_number") or has_non_empty_text(
                person, "document"
            )
            status_name = DOC_STATUS_PRESENT if has_doc else DOC_STATUS_MISSING
            document_counter[status_name] += 1

        ordered_documents = sorted(document_counter.items(), key=lambda item: item[0])
        return [
            PersonDocumentSummary(document_status=status_name, person_count=count)
            for status_name, count in ordered_documents
        ]

    async def get_registration_trend(self, months: int) -> PersonRegistrationTrend:
        """Calculates monthly registration counts using the Lima calendar.

        Args:
            months: Number of calendar months to include ending with the current month.

        Returns:
            PersonRegistrationTrend: Monthly registration counts and excluded count.
        """
        current_month = datetime.now(BUSINESS_TIMEZONE).replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        start_date = _shift_month(current_month, -(months - 1))
        end_date = _shift_month(current_month, 1)

        persons = await self.repository.get_all_persons()
        counts: Counter[tuple[int, int]] = Counter()
        excluded = 0
        for person in persons:
            created = _normalize_created_date(person.get("created_date"))
            if created is None:
                excluded += 1
            elif start_date <= created < end_date:
                counts[(created.year, created.month)] += 1

        periods = [_shift_month(start_date, offset) for offset in range(months)]
        return PersonRegistrationTrend(
            months=[
                PersonRegistrationMonth(
                    year=period.year,
                    month=period.month,
                    period=f"{period.year:04d}-{period.month:02d}",
                    person_count=counts.get((period.year, period.month), 0),
                )
                for period in periods
            ],
            excluded_without_created_date=excluded,
        )
