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
DEFAULT_LOCATION_NAME = "Sin ubicacion"
CONTACT_BOTH = "telefono_y_correo"
CONTACT_ONLY_PHONE = "solo_telefono"
CONTACT_ONLY_EMAIL = "solo_correo"
CONTACT_NONE = "sin_contacto"
DOC_STATUS_PRESENT = "con_documento"
DOC_STATUS_MISSING = "sin_documento"


def _classify_person_contact(person: dict[str, Any]) -> str:
    """Classifies the person contact availability into defined status categories.

    Args:
        person: Raw person record containing contact fields.

    Returns:
        str: Standardized contact status category.
    """
    has_phone = bool(person.get("phone") and str(person.get("phone")).strip())
    has_email = bool(person.get("email") and str(person.get("email")).strip())
    # Prioritize dual-channel contact availability before single channel fallbacks
    if has_phone and has_email:
        return CONTACT_BOTH
    if has_phone:
        return CONTACT_ONLY_PHONE
    if has_email:
        return CONTACT_ONLY_EMAIL
    return CONTACT_NONE


def _build_region_map(geographic_records: list[dict[str, Any]]) -> dict[str, str]:
    """Indexes region name by geographic ubigeo code.

    Args:
        geographic_records: List of ubigeo document dictionaries.

    Returns:
        dict[str, str]: Mapping of ubigeo code to region name.
    """
    return {
        record.get("code", ""): (record.get("region") or DEFAULT_LOCATION_NAME)
        for record in geographic_records
        if record.get("code")
    }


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
        """Calculates person distribution based on contact channel availability.

        Returns:
            list[PersonContactSummary]: Breakdown by contact availability status.
        """
        persons = await self.repository.get_all_persons()
        status_counter: Counter[str] = Counter()

        for person in persons:
            status_name = _classify_person_contact(person)
            status_counter[status_name] += 1

        ordered_statuses = sorted(status_counter.items(), key=lambda item: item[0])
        return [
            PersonContactSummary(contact_status=status_name, person_count=count)
            for status_name, count in ordered_statuses
        ]

    async def get_role_location_summary(self) -> list[PersonRoleLocationSummary]:
        """Calculates joint distribution of persons by role and region.

        Returns:
            list[PersonRoleLocationSummary]: Grouped role and location counts.
        """
        persons = await self.repository.get_all_persons()
        region_map = _build_region_map(await self.repository.get_all_ubigeos())

        cross_counter: Counter[tuple[str, str]] = Counter()
        for person in persons:
            role_name = person.get("role") or DEFAULT_ROLE_NAME
            location_name = region_map.get(person.get("ubigeo_code", ""), DEFAULT_LOCATION_NAME)
            cross_counter[(role_name, location_name)] += 1

        ordered_pairs = sorted(cross_counter.items(), key=lambda entry: (-entry[1], entry[0][0], entry[0][1]))
        return [
            PersonRoleLocationSummary(role=role_name, location=location_name, person_count=person_count)
            for (role_name, location_name), person_count in ordered_pairs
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
