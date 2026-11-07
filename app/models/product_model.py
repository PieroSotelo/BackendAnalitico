"""Pydantic models for the product master entity."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProductCategoryResponse(BaseModel):
    """Category information associated with an agrochemical product."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    description: str | None = None


class ProductSupplierResponse(BaseModel):
    """Supplier information associated with a product."""

    model_config = ConfigDict(from_attributes=True)

    commercial_name: str
    ruc: str


class ProductResponse(BaseModel):
    """Public representation of a product document."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="MongoDB identifier converted to string")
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
    """Summary of product count and average unit price per category."""

    category_name: str
    product_count: int = Field(ge=0)
    average_unit_price: float = Field(ge=0)


class ExpiringProductResponse(ProductResponse):
    """Product whose expiration date falls within the queried window."""


class ProductSupplierSummary(BaseModel):
    """Summary of agrochemicals grouped by supplier."""

    supplier_commercial_name: str
    supplier_ruc: str
    product_count: int = Field(ge=0)
    average_unit_price: float = Field(ge=0)
    products: list[str] = Field(default_factory=list)


class ProductPriceRangeSummary(BaseModel):
    """Summary of products classified by price tier."""

    price_range: str
    product_count: int = Field(ge=0)


class ProductInventorySummary(BaseModel):
    """Summary of product inventory metrics grouped by state."""

    state: str
    product_count: int = Field(ge=0)
    total_quantity: int = Field(ge=0)
    average_quantity: float = Field(ge=0)


class ProductExpirationSummary(BaseModel):
    """Summary of products by expiration status category."""

    status: str
    product_count: int = Field(ge=0)
