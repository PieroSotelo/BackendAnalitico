"""Response models for SQL Server sales analytics."""

from datetime import datetime

from pydantic import BaseModel, Field


class ProductSalesSummary(BaseModel):
    """Aggregated sales for one product."""

    product_id: str
    order_count: int = Field(ge=0)
    units_sold: float = Field(ge=0)
    sales_total: float = Field(ge=0)
    first_sale_date: datetime | None = None
    last_sale_date: datetime | None = None
