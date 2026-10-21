"""Endpoints HTTP de analitica para product."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategorySummary,
    ProductExpirationSummary,
    ProductInventorySummary,
    ProductPriceRangeSummary,
    ProductSupplierSummary,
)
from app.repositories.product_repository import ProductRepository
from app.services.product_service import ProductService


router = APIRouter(prefix="/products/analytics", tags=["Products"])


def get_product_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> ProductService:
    """Construye el servicio usando la coleccion product."""

    return ProductService(ProductRepository(database, "product"))


@router.get(
    "/category-summary",
    response_model=list[ProductCategorySummary],
    summary="Resumen de agroquimicos por categoria",
    description="Agrupa productos por category.name y calcula el precio promedio.",
)
async def get_category_summary(
    service: ProductService = Depends(get_product_service),
) -> list[ProductCategorySummary]:
    """Consulta la distribucion de productos por categoria."""

    return await service.get_category_summary()


@router.get(
    "/expiring-soon",
    response_model=list[ExpiringProductResponse],
    summary="Productos proximos a vencer",
    description="Lista productos cuya expiration_date esta dentro del periodo indicado.",
)
async def get_expiring_products(
    days_ahead: Annotated[int, Query(ge=1, le=3650, description="Dias desde hoy para buscar vencimientos")] = 30,
    service: ProductService = Depends(get_product_service),
) -> list[ExpiringProductResponse]:
    """Consulta productos que venceran pronto."""

    return await service.get_products_expiring_soon(days_ahead)


@router.get(
    "/supplier-summary",
    response_model=list[ProductSupplierSummary],
    summary="Resumen de agroquimicos por proveedor",
    description="Agrupa productos por supplier.commercial_name.",
)
async def get_supplier_summary(
    service: ProductService = Depends(get_product_service),
) -> list[ProductSupplierSummary]:
    """Consulta la distribucion de productos por proveedor."""

    return await service.get_supplier_summary()


@router.get("/price-range-summary", response_model=list[ProductPriceRangeSummary])
async def get_price_range_summary(
    service: ProductService = Depends(get_product_service),
) -> list[ProductPriceRangeSummary]:
    """Agrupa productos por rangos de precio."""

    return await service.get_price_range_summary()


@router.get(
    "/inventory-summary",
    response_model=list[ProductInventorySummary],
    summary="Resumen de inventario por estado",
    description="Agrupa productos por state y calcula cantidades disponibles.",
)
async def get_inventory_summary(
    service: ProductService = Depends(get_product_service),
) -> list[ProductInventorySummary]:
    """Resume cantidad de productos e inventario por estado."""

    return await service.get_inventory_summary()


@router.get("/expiration-summary", response_model=list[ProductExpirationSummary])
async def get_expiration_summary(
    service: ProductService = Depends(get_product_service),
) -> list[ProductExpirationSummary]:
    """Resume productos vencidos, vigentes o sin fecha."""

    return await service.get_expiration_summary()
