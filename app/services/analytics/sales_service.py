"""Sales analytics service."""

from datetime import datetime

from app.models.sales_model import ProductSalesSummary
from app.repositories.sqlserver.sales_repository import SalesRepository


class SalesAnalyticsService:
    """Coordinates validated sales analytics queries."""

    def __init__(self, repository: SalesRepository) -> None:
        self.repository = repository

    async def get_product_sales_summary(
        self,
        product_id: str | None = None,
        status: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[ProductSalesSummary]:
        """Returns product sales totals using SQL Server aggregation."""
        records = await self.repository.get_product_sales_summary(
            product_id, status, date_from, date_to
        )
        return [ProductSalesSummary.model_validate(record) for record in records]
