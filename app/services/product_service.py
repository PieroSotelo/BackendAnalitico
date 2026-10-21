"""Reglas de negocio para los reportes analiticos de product."""

from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategorySummary,
    ProductExpirationSummary,
    ProductInventorySummary,
    ProductPriceRangeSummary,
    ProductSupplierSummary,
)
from app.repositories.product_repository import ProductRepository


class ProductService:
    """Transforma resultados del repositorio a contratos de API."""

    def __init__(self, repository: ProductRepository) -> None:
        self.repository = repository

    async def get_category_summary(self) -> list[ProductCategorySummary]:
        """Devuelve conteo y precio promedio por categoria."""

        rows = await self.repository.get_category_summary()
        return [ProductCategorySummary.model_validate(row) for row in rows]

    async def get_products_expiring_soon(self, days_ahead: int) -> list[ExpiringProductResponse]:
        """Devuelve productos proximos a vencer."""

        rows = await self.repository.get_products_expiring_soon(days_ahead)
        return [ExpiringProductResponse.model_validate(row) for row in rows]

    async def get_supplier_summary(self) -> list[ProductSupplierSummary]:
        """Devuelve el resumen de productos por proveedor."""

        rows = await self.repository.get_supplier_summary()
        return [ProductSupplierSummary.model_validate(row) for row in rows]

    async def get_price_range_summary(self) -> list[ProductPriceRangeSummary]:
        rows = await self.repository.get_price_range_summary()
        return [ProductPriceRangeSummary.model_validate(row) for row in rows]

    async def get_inventory_summary(self) -> list[ProductInventorySummary]:
        rows = await self.repository.get_inventory_summary()
        return [ProductInventorySummary.model_validate(row) for row in rows]

    async def get_expiration_summary(self) -> list[ProductExpirationSummary]:
        rows = await self.repository.get_expiration_summary()
        return [ProductExpirationSummary.model_validate(row) for row in rows]
