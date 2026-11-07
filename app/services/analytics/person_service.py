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
    """Classifies the person contact availability into defined status categories."""
    has_phone = bool(person.get("phone") and str(person.get("phone")).strip())
    has_email = bool(person.get("email") and str(person.get("email")).strip())
    if has_phone and has_email:
        return CONTACT_BOTH
    if has_phone:
        return CONTACT_ONLY_PHONE
    if has_email:
        return CONTACT_ONLY_EMAIL
    return CONTACT_NONE


def _build_region_map(ubigeos: list[dict[str, Any]]) -> dict[str, str]:
    """Indexes region name by ubigeo code."""
    return {
        u.get("code", ""): (u.get("region") or DEFAULT_LOCATION_NAME)
        for u in ubigeos
        if u.get("code")
    }


class PersonAnalyticsService:
    """Calculates analytics metrics and indicators for persons."""

    def __init__(self, repository: PersonRepository) -> None:
        """Initializes the service with a person repository."""
        self.repository = repository

    async def get_persons(
        self,
        document: str | None = None,
        name: str | None = None,
        role: str | None = None,
    ) -> list[PersonResponse]:
        """Queries and validates person records matching criteria."""
        rows = await self.repository.get_persons_by_identity(document, name, role)
        return [PersonResponse.model_validate(row) for row in rows]

    async def get_role_summary(self) -> list[PersonRoleSummary]:
        """Calculates person count aggregated by role."""
        persons = await self.repository.get_all_persons()
        counter: Counter[str] = Counter()
        for person in persons:
            role = person.get("role") or DEFAULT_ROLE_NAME
            counter[role] += 1

        ordered = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            PersonRoleSummary(role=role, person_count=count)
            for role, count in ordered
        ]

    async def get_location_summary(self) -> list[PersonLocationSummary]:
        """Calculates person distribution across regions or provinces."""
        persons = await self.repository.get_all_persons()
        ubigeos = await self.repository.get_all_ubigeos()

        location_map = {
            u.get("code"): (u.get("region") or u.get("province"))
            for u in ubigeos
            if u.get("code") and (u.get("region") or u.get("province"))
        }

        counter: Counter[str] = Counter()
        for person in persons:
            code = person.get("ubigeo_code")
            if code in location_map:
                counter[location_map[code]] += 1

        ordered = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            PersonLocationSummary(location=loc, person_count=count)
            for loc, count in ordered
        ]

    async def get_contact_summary(self) -> list[PersonContactSummary]:
        """Calculates person distribution based on contact channel availability."""
        persons = await self.repository.get_all_persons()
        counter: Counter[str] = Counter()

        for person in persons:
            status = _classify_person_contact(person)
            counter[status] += 1

        ordered = sorted(counter.items(), key=lambda item: item[0])
        return [
            PersonContactSummary(contact_status=status, person_count=count)
            for status, count in ordered
        ]

    async def get_role_location_summary(self) -> list[PersonRoleLocationSummary]:
        """Calculates joint distribution of persons by role and region."""
        persons = await self.repository.get_all_persons()
        region_map = _build_region_map(await self.repository.get_all_ubigeos())

        counter: Counter[tuple[str, str]] = Counter()
        for person in persons:
            role = person.get("role") or DEFAULT_ROLE_NAME
            location = region_map.get(person.get("ubigeo_code", ""), DEFAULT_LOCATION_NAME)
            counter[(role, location)] += 1

        ordered = sorted(counter.items(), key=lambda i: (-i[1], i[0][0], i[0][1]))
        return [
            PersonRoleLocationSummary(role=r, location=loc, person_count=cnt)
            for (r, loc), cnt in ordered
        ]

    async def get_document_summary(self) -> list[PersonDocumentSummary]:
        """Calculates distribution of persons by identity document presence."""
        persons = await self.repository.get_all_persons()
        counter: Counter[str] = Counter()

        for person in persons:
            doc = person.get("document_number") or person.get("document")
            status = DOC_STATUS_PRESENT if (doc and str(doc).strip()) else DOC_STATUS_MISSING
            counter[status] += 1

        ordered = sorted(counter.items(), key=lambda item: item[0])
        return [
            PersonDocumentSummary(document_status=status, person_count=count)
            for status, count in ordered
        ]
