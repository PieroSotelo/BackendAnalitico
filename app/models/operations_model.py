"""Response models for transactional module dashboard analytics."""

from pydantic import BaseModel, Field


class MonthlySalesSummary(BaseModel):
    """Aggregated orders and revenue for one calendar month."""

    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    order_count: int = Field(ge=0)
    sales_total: float = Field(ge=0)


class PaymentMethodSummary(BaseModel):
    """Aggregated orders and revenue by payment method."""

    payment_method: str
    order_count: int = Field(ge=0)
    sales_total: float = Field(ge=0)


class StockWarehouseSummary(BaseModel):
    """Aggregated inventory quantity and products by warehouse."""

    warehouse_id: str
    product_count: int = Field(ge=0)
    total_quantity: int = Field(ge=0)


class MovementTypeSummary(BaseModel):
    """Aggregated stock movement count and quantity by movement type."""

    movement_type: str
    movement_count: int = Field(ge=0)
    total_quantity: int = Field(ge=0)
