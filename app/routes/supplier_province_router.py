"""HTTP route for supplier province analytics."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.models.supplier_model import SupplierProvinceSummary
from app.routes.supplier_dependencies import get_supplier_service
from app.services.analytics.supplier_service import SupplierAnalyticsService

RegionQuery = Annotated[
    str | None,
    Query(
        min_length=1,
        max_length=50,
        pattern=r".*\S.*",
        description="Filtrar por nombre de región (hasta 50 caracteres)",
    ),
]
ProvinceQuery = Annotated[
    str | None,
    Query(
        min_length=1,
        max_length=50,
        pattern=r".*\S.*",
        description="Filtrar por nombre o coincidencia de provincia (hasta 50 caracteres)",
    ),
]
MinimumSuppliersQuery = Annotated[
    int | None,
    Query(
        ge=1,
        le=10000,
        description="Filtrar provincias con una cantidad mínima de proveedores (>= 1)",
    ),
]

router = APIRouter()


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
    region: RegionQuery = None,
    province: ProvinceQuery = None,
    min_suppliers: MinimumSuppliersQuery = None,
    service: SupplierAnalyticsService = Depends(get_supplier_service),
) -> list[SupplierProvinceSummary]:
    """Retrieves provincial supplier counts with optional filters.

    Args:
        region: Optional region name filter.
        province: Optional province name search filter.
        min_suppliers: Optional minimum supplier count threshold.
        service: Injected supplier analytics service.

    Returns:
        list[SupplierProvinceSummary]: Provincial supplier distribution.
    """
    return await service.get_province_summary(
        region=region.strip() if region else None,
        province=province.strip() if province else None,
        min_suppliers=min_suppliers,
    )
