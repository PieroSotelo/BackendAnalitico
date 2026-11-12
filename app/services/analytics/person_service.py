"""Analytics service for person business metrics and indicators."""

from collections import Counter
from typing import Any

from app.models.person_model import (
    PersonContactSummary,
    PersonDocumentSummary,
    PersonLocationSummary,
    PersonResponse,
    PersonRoleLocationSummary,
    PersonRoleSummary,
)
from app.repositories.person_repository import PersonRepository

DEFAULT_ROLE_NAME = "Sin rol"
DOC_STATUS_PRESENT = "con_documento"
DOC_STATUS_MISSING = "sin_documento"


def _classify_person_contact(person: dict[str, Any]) -> str:
    """Classifies a person by the availability of phone and email."""
    has_phone = bool(person.get("phone") and str(person.get("phone")).strip())
    has_email = bool(person.get("email") and str(person.get("email")).strip())
    if has_phone and has_email:
        return "telefono_y_correo"
    if has_phone:
        return "solo_telefono"
    if has_email:
        return "solo_correo"
    return "sin_contacto"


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
        """Calculates person distribution across regions or provinces.

        Returns:
            list[PersonLocationSummary]: Summary list of locations and counts.
        """
        persons = await self.repository.get_all_persons()
        geographic_records = await self.repository.get_all_ubigeos()

        location_map = {
            record.get("code"): (record.get("region") or record.get("province"))
            for record in geographic_records
            if record.get("code") and (record.get("region") or record.get("province"))
        }

        location_counter: Counter[str] = Counter()
        for person in persons:
            ubigeo_code = person.get("ubigeo_code")
            if ubigeo_code in location_map:
                location_counter[location_map[ubigeo_code]] += 1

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
        return [
            PersonRoleLocationSummary(
                role=record["_id"]["role"],
                location=record["_id"]["location"],
                person_count=record["person_count"],
            )
            for record in await self.repository.get_role_location_summary(role, region)
        ]

    async def get_document_summary(self) -> list[PersonDocumentSummary]:
        """Calculates distribution of persons by identity document presence.

        Returns:
            list[PersonDocumentSummary]: Summary of document status counts.
        """
        persons = await self.repository.get_all_persons()
        document_counter: Counter[str] = Counter()

        for person in persons:
            document_value = person.get("document_number") or person.get("document")
            status_name = DOC_STATUS_PRESENT if (document_value and str(document_value).strip()) else DOC_STATUS_MISSING
            document_counter[status_name] += 1

        ordered_documents = sorted(document_counter.items(), key=lambda item: item[0])
        return [
            PersonDocumentSummary(document_status=status_name, person_count=count)
            for status_name, count in ordered_documents
        ]
