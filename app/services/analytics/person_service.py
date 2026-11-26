"""Analytics service for person business metrics and indicators."""

from collections import Counter

from app.models.person_model import (
    PersonContactSummary,
    PersonDocumentSummary,
    PersonLocationSummary,
    PersonRegistrationTrend,
    PersonResponse,
    PersonRoleLocationSummary,
    PersonRoleSummary,
)
from app.repositories.person_repository import PersonRepository
from app.services.analytics.contact_helpers import has_non_empty_text
from app.services.analytics.person_helpers import (
    DEFAULT_DISTRICT_NAME,
    DEFAULT_ROLE_NAME,
    DOC_STATUS_MISSING,
    DOC_STATUS_PRESENT,
    _build_registration_trend,
    _build_role_location_summary,
    _classify_person_contact,
)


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
            geographic_code = person.get("ubigeo_code")
            district = location_map.get(geographic_code)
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
        return _build_role_location_summary(
            persons, region_map, role_filter, region_filter
        )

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
        persons = await self.repository.get_all_persons()
        return _build_registration_trend(persons, months)
