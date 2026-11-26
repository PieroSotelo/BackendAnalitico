"""Sales analytics service."""

from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.models.sales_model import ProductSalesSummary
from app.repositories.sqlserver.sales_repository import SalesRepository


def _new_sales_bucket() -> dict[str, Any]:
    """Creates an empty accumulator for one product."""
    return {
        "orders": set(),
        "units_sold": Decimal(0),
        "sales_total": Decimal(0),
        "dates": [],
    }


def _to_product_sales_summary(
    product_id: str, bucket: dict[str, Any]
) -> ProductSalesSummary:
    """Converts one accumulated product bucket to its response model."""
    dates = bucket["dates"]
    return ProductSalesSummary(
        product_id=product_id,
        order_count=len(bucket["orders"]),
        units_sold=float(bucket["units_sold"]),
        sales_total=float(bucket["sales_total"]),
        first_sale_date=min(dates) if dates else None,
        last_sale_date=max(dates) if dates else None,
    )


def _aggregate_sales_records(records: list[dict[str, Any]]) -> list[ProductSalesSummary]:
    """Calculates sales counts, totals, and date bounds grouped by product."""
    grouped: dict[str, dict[str, Any]] = defaultdict(_new_sales_bucket)
    for record in records:
        bucket = grouped[record["product_id"]]
        bucket["orders"].add(record["order_id"])
        bucket["units_sold"] += Decimal(record["quantity"] or 0)
        bucket["sales_total"] += Decimal(record["sub_total"] or 0)
        if record["sale_date"] is not None:
            bucket["dates"].append(record["sale_date"])

    summaries = [
        _to_product_sales_summary(product_id, bucket)
        for product_id, bucket in grouped.items()
    ]
    return sorted(summaries, key=lambda item: (-item.sales_total, item.product_id))


class SalesAnalyticsService:
    """Coordinates validated sales analytics queries."""

    def __init__(self, repository: SalesRepository) -> None:
        """Initializes the service with its data-access dependency.

        Args:
            repository: SQL Server repository providing raw sales rows.
        """
        self.repository = repository

    async def get_product_sales_summary(
        self,
        product_id: str | None = None,
        status: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[ProductSalesSummary]:
        """Calculates sales indicators grouped by product.

        Args:
            product_id: Optional product identifier filter.
            status: Optional exact sale status filter.
            date_from: Optional inclusive lower date bound.
            date_to: Optional exclusive upper date bound.

        Returns:
            list[ProductSalesSummary]: Sales counts, totals, and date bounds.
        """
        records = await self.repository.get_product_sales_records(
            product_id, status, date_from, date_to
        )
        return _aggregate_sales_records(records)
