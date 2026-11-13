"""HTTP endpoints for supplier analytics."""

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
from app.services.analytics.supplier_service import SupplierAnalyticsService

router = APIRouter(prefix="/suppliers/analytics", tags=["Suppliers"])


def get_supplier_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> SupplierAnalyticsService:
    """Builds the supplier analytics service using the database dependency.

    Args:
        database: Active MongoDB database connection.

    Returns:
        SupplierAnalyticsService: Configured supplier analytics service instance.
    """
    settings = get_settings()
    repository = SupplierRepository(database, settings.suppliers_collection)
    return SupplierAnalyticsService(repository)


@router.get(
    "/region-summary",
    response_model=list[SupplierRegionSummary],
    summary="Distribucion de proveedores por region",
    description="Cuenta proveedores agrupados por location.region.",
)
async def get_region_summary(
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierRegionSummary]:
    """Retrieves distribution of suppliers by geographic region.

    Args:
        service: Injected supplier analytics service.

    Returns:
        list[SupplierRegionSummary]: Regional supplier counts.
    """
    return await service.get_region_distribution()


@router.get(
    "/contacts-summary",
    response_model=list[SupplierContactsSummary],
    summary="Resumen por cantidad de contactos",
    description="Agrupa proveedores segun la cantidad de elementos en contacts.",
)
async def get_contacts_summary(
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierContactsSummary]:
    """Retrieves distribution of suppliers by number of registered contacts.

    Args:
        service: Injected supplier analytics service.

    Returns:
        list[SupplierContactsSummary]: Contact count distribution.
    """
    return await service.get_contacts_distribution()


@router.get(
    "/suppliers",
    response_model=list[SupplierResponse],
    summary="Listado de suppliers por identidad",
    description="Lista suppliers proyectando RUC, nombre comercial, ubicacion y contactos.",
)
async def get_suppliers(
    ruc: Annotated[str | None, Query(description="Filtrar por RUC exacto")] = None,
    commercial_name: Annotated[str | None, Query(description="Buscar por nombre comercial")] = None,
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierResponse]:
    """Retrieves suppliers matching optional RUC or commercial name filters.

    Args:
        ruc: Optional exact RUC filter.
        commercial_name: Optional commercial name search substring.
        service: Injected supplier analytics service.

    Returns:
        list[SupplierResponse]: Matching supplier records.
    """
    return await service.get_suppliers(ruc, commercial_name)


@router.get(
    "/contact-coverage-summary",
    response_model=list[SupplierContactCoverageSummary],
    summary="Resumen de cobertura de contacto",
    description="Resume la disponibilidad de telefono y correo.",
)
async def get_contact_coverage_summary(
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierContactCoverageSummary]:
    """Retrieves distribution of suppliers by contact channel availability.

    Args:
        service: Injected supplier analytics service.

    Returns:
        list[SupplierContactCoverageSummary]: Contact availability breakdown.
    """
    return await service.get_contact_coverage_summary()


@router.get(
    "/province-summary",
    response_model=list[SupplierProvinceSummary],
    summary="Resumen de proveedores por provincia",
    description=(
        "Agrupa proveedores por provincia aplicando agregación en MongoDB. "
        "Admite parámetros dinámicos para filtrar por región, nombre o coincidencia "
        "de provincia y umbral mínimo de proveedores."
    ),
)
async def get_province_summary(
    region: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=50,
            pattern=r".*\S.*",
            description="Filtrar por nombre de región (hasta 50 caracteres)",
        ),
    ] = None,
    province: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=50,
            pattern=r".*\S.*",
            description="Filtrar por nombre o coincidencia de provincia (hasta 50 caracteres)",
        ),
    ] = None,
    min_suppliers: Annotated[
        int | None,
        Query(
            ge=1,
            le=10000,
            description="Filtrar provincias con una cantidad mínima de proveedores (>= 1)",
        ),
    ] = None,
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierProvinceSummary]:
    """Retrieves distribution of suppliers by province with dynamic filters.

    Args:
        region: Optional region name filter.
        province: Optional province name search filter.
        min_suppliers: Optional minimum supplier count threshold.
        service: Injected supplier analytics service.

    Returns:
        list[SupplierProvinceSummary]: Provincial supplier distribution.
    """
    cleaned_region = region.strip() if region else None
    cleaned_province = province.strip() if province else None
    return await service.get_province_summary(
        region=cleaned_region,
        province=cleaned_province,
        min_suppliers=min_suppliers,
    )


@router.get(
    "/completeness-summary",
    response_model=list[SupplierCompletenessSummary],
    summary="Resumen de completitud de perfil",
    description="Resume la completitud del perfil del proveedor.",
)
async def get_completeness_summary(
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierCompletenessSummary]:
    """Retrieves supplier counts grouped by profile completeness.

    Args:
        service: Injected supplier analytics service.

    Returns:
        list[SupplierCompletenessSummary]: Completeness status summary.
    """
    return await service.get_completeness_summary()
