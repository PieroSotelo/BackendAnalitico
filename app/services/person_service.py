"""Reglas de negocio para las consultas de persons."""

from app.models.person_model import (
    PersonContactSummary,
    PersonDocumentSummary,
    PersonLocationSummary,
    PersonResponse,
    PersonRoleLocationSummary,
    PersonRoleSummary,
)
from app.repositories.person_repository import PersonRepository


class PersonService:
    """Transforma los resultados del repositorio a contratos de API."""

    def __init__(self, repository: PersonRepository) -> None:
        self.repository = repository

    async def get_persons(
        self,
        document: str | None = None,
        name: str | None = None,
        role: str | None = None,
    ) -> list[PersonResponse]:
        """Devuelve personas filtradas opcionalmente por identidad o rol."""

        rows = await self.repository.get_persons_by_identity(document, name, role)
        return [PersonResponse.model_validate(row) for row in rows]

    async def get_role_summary(self) -> list[PersonRoleSummary]:
        """Devuelve la distribucion de personas por rol."""

        rows = await self.repository.get_role_summary()
        return [PersonRoleSummary.model_validate(row) for row in rows]

    async def get_location_summary(self) -> list[PersonLocationSummary]:
        """Devuelve la distribucion de personas por region o provincia."""

        rows = await self.repository.get_location_summary()
        return [PersonLocationSummary.model_validate(row) for row in rows]

    async def get_contact_summary(self) -> list[PersonContactSummary]:
        rows = await self.repository.get_contact_summary()
        return [PersonContactSummary.model_validate(row) for row in rows]

    async def get_role_location_summary(self) -> list[PersonRoleLocationSummary]:
        rows = await self.repository.get_role_location_summary()
        return [PersonRoleLocationSummary.model_validate(row) for row in rows]

    async def get_document_summary(self) -> list[PersonDocumentSummary]:
        rows = await self.repository.get_document_summary()
        return [PersonDocumentSummary.model_validate(row) for row in rows]
