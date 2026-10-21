"""Modelos Pydantic para el documento maestro product."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProductCategoryResponse(BaseModel):
    """Categoria del agroquimico."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    description: str | None = None


class ProductSupplierResponse(BaseModel):
    """Proveedor asociado al producto."""

    model_config = ConfigDict(from_attributes=True)

    commercial_name: str
    ruc: str


class ProductResponse(BaseModel):
    """Representacion del documento product."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="Identificador MongoDB convertido a string")
    name: str
    description: str | None = None
    media_unit: str
    unit_price: float = Field(ge=0)
    quantity: int = Field(ge=0)
    expiration_date: datetime
    state: str
    created_date: datetime | None = None
    updated_date: datetime | None = None
    category: ProductCategoryResponse
    supplier: ProductSupplierResponse


class ProductCategorySummary(BaseModel):
    """Conteo y precio promedio por categoria."""

    category_name: str
    product_count: int = Field(ge=0)
    average_unit_price: float = Field(ge=0)


class ExpiringProductResponse(ProductResponse):
    """Producto cuyo vencimiento esta dentro del periodo consultado."""


class ProductSupplierSummary(BaseModel):
    """Resumen de agroquimicos agrupados por proveedor."""

    supplier_commercial_name: str
    supplier_ruc: str
    product_count: int = Field(ge=0)
    average_unit_price: float = Field(ge=0)
    products: list[str] = Field(default_factory=list)


class ProductPriceRangeSummary(BaseModel):
    price_range: str
    product_count: int = Field(ge=0)


class ProductInventorySummary(BaseModel):
    state: str
    product_count: int = Field(ge=0)
    total_quantity: int = Field(ge=0)
    average_quantity: float = Field(ge=0)


class ProductExpirationSummary(BaseModel):
    status: str
    product_count: int = Field(ge=0)
