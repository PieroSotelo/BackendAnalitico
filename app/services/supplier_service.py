"""Reglas de negocio para los reportes analiticos de suppliers."""

from app.models.supplier_model import (
    SupplierCompletenessSummary,
    SupplierContactCoverageSummary,
    SupplierContactsSummary,
    SupplierProvinceSummary,
    SupplierRegionSummary,
    SupplierResponse,
)
from app.repositories.supplier_repository import SupplierRepository


class SupplierService:
    """Transforma los resultados del repositorio a contratos de API."""

    def __init__(self, repository: SupplierRepository) -> None:
        self.repository = repository

    async def get_region_distribution(self) -> list[SupplierRegionSummary]:
        """Devuelve la distribucion de proveedores por region."""

        rows = await self.repository.get_supplier_distribution_by_region()
        return [SupplierRegionSummary.model_validate(row) for row in rows]

    async def get_contacts_distribution(self) -> list[SupplierContactsSummary]:
        """Devuelve la distribucion por cantidad de contactos."""

        rows = await self.repository.get_supplier_distribution_by_contacts()
        return [SupplierContactsSummary.model_validate(row) for row in rows]

    async def get_suppliers(
        self,
        ruc: str | None = None,
        commercial_name: str | None = None,
    ) -> list[SupplierResponse]:
        """Devuelve suppliers filtrados opcionalmente por RUC o nombre comercial."""

        rows = await self.repository.get_suppliers_by_identity(ruc, commercial_name)
        return [SupplierResponse.model_validate(row) for row in rows]

    async def get_contact_coverage_summary(self) -> list[SupplierContactCoverageSummary]:
        rows = await self.repository.get_contact_coverage_summary()
        return [SupplierContactCoverageSummary.model_validate(row) for row in rows]

    async def get_province_summary(self) -> list[SupplierProvinceSummary]:
        rows = await self.repository.get_province_summary()
        return [SupplierProvinceSummary.model_validate(row) for row in rows]

    async def get_completeness_summary(self) -> list[SupplierCompletenessSummary]:
        rows = await self.repository.get_completeness_summary()
        return [SupplierCompletenessSummary.model_validate(row) for row in rows]
