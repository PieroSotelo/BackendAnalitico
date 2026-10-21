"""Endpoints HTTP de analitica para suppliers."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config.settings import get_settings
from app.database.mongodb import get_database
from app.models.supplier_model import (
    SupplierCompletenessSummary,
    SupplierContactCoverageSummary,
    SupplierContactsSummary,
    SupplierProvinceSummary,
    SupplierRegionSummary,
    SupplierResponse,
)
from app.repositories.supplier_repository import SupplierRepository
from app.services.supplier_service import SupplierService


router = APIRouter(prefix="/suppliers/analytics", tags=["Suppliers"])


def get_supplier_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> SupplierService:
    """Construye el servicio usando la base de datos de la aplicacion."""

    settings = get_settings()
    repository = SupplierRepository(database, settings.suppliers_collection)
    return SupplierService(repository)


@router.get(
    "/region-summary",
    response_model=list[SupplierRegionSummary],
    summary="Distribucion de proveedores por region",
    description="Cuenta proveedores agrupados por location.region.",
)
async def get_region_summary(
    service: SupplierService = Depends(get_supplier_service),
) -> list[SupplierRegionSummary]:
    """Consulta la distribucion geografica de suppliers."""

    return await service.get_region_distribution()


@router.get(
    "/contacts-summary",
    response_model=list[SupplierContactsSummary],
    summary="Resumen por cantidad de contactos",
    description="Agrupa proveedores segun la cantidad de elementos en contacts.",
)
async def get_contacts_summary(
    service: SupplierService = Depends(get_supplier_service),
) -> list[SupplierContactsSummary]:
    """Consulta la distribucion de contactos registrados."""

    return await service.get_contacts_distribution()


@router.get(
    "/suppliers",
    response_model=list[SupplierResponse],
    summary="Listado de suppliers por identidad",
    description="Lista suppliers proyectando RUC, nombre comercial, ubicacion y contactos. El esquema supplier no contiene un campo de estado activo.",
)
async def get_suppliers(
    ruc: Annotated[str | None, Query(description="Filtrar por RUC exacto")] = None,
    commercial_name: Annotated[str | None, Query(description="Buscar por nombre comercial")] = None,
    service: SupplierService = Depends(get_supplier_service),
) -> list[SupplierResponse]:
    """Consulta suppliers filtrados por RUC o nombre comercial."""

    return await service.get_suppliers(ruc, commercial_name)


@router.get("/contact-coverage-summary", response_model=list[SupplierContactCoverageSummary])
async def get_contact_coverage_summary(
    service: SupplierService = Depends(get_supplier_service),
) -> list[SupplierContactCoverageSummary]:
    """Resume la disponibilidad de telefono y correo."""

    return await service.get_contact_coverage_summary()


@router.get("/province-summary", response_model=list[SupplierProvinceSummary])
async def get_province_summary(
    service: SupplierService = Depends(get_supplier_service),
) -> list[SupplierProvinceSummary]:
    """Agrupa proveedores por provincia."""

    return await service.get_province_summary()


@router.get("/completeness-summary", response_model=list[SupplierCompletenessSummary])
async def get_completeness_summary(
    service: SupplierService = Depends(get_supplier_service),
) -> list[SupplierCompletenessSummary]:
    """Resume la completitud del perfil del proveedor."""

    return await service.get_completeness_summary()
