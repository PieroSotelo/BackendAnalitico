"""Analytics service for product business metrics and indicators."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategorySummary,
    ProductExpirationSummary,
    ProductInventorySummary,
    ProductPriceRangeSummary,
    ProductSupplierSummary,
)
from app.repositories.product_repository import ProductRepository
from app.services.analytics.product_helpers import (
    DEFAULT_EXPIRATION_DAYS,
    DEFAULT_PRODUCT_STATE,
    EXPIRATION_ACTIVE,
    EXPIRATION_EXPIRED,
    EXPIRATION_NO_DATE,
    PRICE_RANGE_TIER_1,
    PRICE_RANGE_TIER_2,
    PRICE_RANGE_TIER_3,
    PRICE_RANGE_TIER_4,
    _build_supplier_summary,
    _classify_price_tier,
    _load_context_maps,
    _parse_datetime,
    _resolve_category,
    _to_expiring_model,
)


class ProductAnalyticsService:
    """Calculates analytics metrics and indicators for products."""

    def __init__(self, repository: ProductRepository) -> None:
        """Initializes the service with a product repository.

        Args:
            repository: Product repository instance for data access.
        """
        self.repository = repository

    async def get_category_summary(self) -> list[ProductCategorySummary]:
        """Calculates product counts and average prices per category.

        Returns:
            list[ProductCategorySummary]: Category summary indicators with averages.
        """
        products = await self.repository.get_all_products()
        category_mapping, _ = await _load_context_maps(self.repository)

        grouped_prices: dict[str, list[float]] = defaultdict(list)
        for product in products:
            category_info = _resolve_category(product, category_mapping)
            price_value = float(product.get("unit_price") or 0.0)
            grouped_prices[category_info["name"]].append(price_value)

        # Round average prices to two decimal places for currency consistency
        summary_results = [
            ProductCategorySummary(
                category_name=name,
                product_count=len(prices),
                average_unit_price=round(sum(prices) / len(prices), 2) if prices else 0.0,
            )
            for name, prices in grouped_prices.items()
        ]
        summary_results.sort(key=lambda item: (-item.product_count, item.category_name))
        return summary_results

    async def get_products_expiring_soon(
        self, days_ahead: int = DEFAULT_EXPIRATION_DAYS
    ) -> list[ExpiringProductResponse]:
        """Filters products with expiration dates inside the window.

        Args:
            days_ahead: Number of days from current time.

        Returns:
            list[ExpiringProductResponse]: Filtered expiring products.
        """
        products = await self.repository.get_all_products()
        category_mapping, supplier_mapping = await _load_context_maps(self.repository)
        current_time = datetime.now(timezone.utc)
        deadline = current_time + timedelta(days=days_ahead)

        expiring_products = [
            _to_expiring_model(product, expiration_date, category_mapping, supplier_mapping)
            for product in products
            if (expiration_date := _parse_datetime(product.get("expiration_date")))
            and current_time <= expiration_date <= deadline
        ]
        expiring_products.sort(key=lambda item: (item.expiration_date, item.name))
        return expiring_products

    async def get_supplier_summary(self) -> list[ProductSupplierSummary]:
        """Calculates product distribution across suppliers.

        Returns:
            list[ProductSupplierSummary]: Supplier summary indicators with counts.
        """
        products = await self.repository.get_all_products()
        _, supplier_mapping = await _load_context_maps(self.repository)
        return _build_supplier_summary(products, supplier_mapping)

    async def get_price_range_summary(self) -> list[ProductPriceRangeSummary]:
        """Classifies products into price ranges and counts occurrences.

        Returns:
            list[ProductPriceRangeSummary]: Breakdown of product counts by price tier.
        """
        products = await self.repository.get_all_products()
        range_counts = {
            PRICE_RANGE_TIER_1: 0,
            PRICE_RANGE_TIER_2: 0,
            PRICE_RANGE_TIER_3: 0,
            PRICE_RANGE_TIER_4: 0,
        }
        for product in products:
            price_value = float(product.get("unit_price") or 0.0)
            range_counts[_classify_price_tier(price_value)] += 1

        ordered_ranges = sorted(range_counts.items(), key=lambda item: item[0])
        return [
            ProductPriceRangeSummary(price_range=price_tier, product_count=product_count)
            for price_tier, product_count in ordered_ranges
        ]

    async def get_inventory_summary(self) -> list[ProductInventorySummary]:
        """Calculates inventory counts and quantities grouped by state.

        Returns:
            list[ProductInventorySummary]: Inventory summary indicators by state.
        """
        products = await self.repository.get_all_products()
        grouped_inventory: dict[str, list[int]] = defaultdict(list)

        for product in products:
            state_name = product.get("state") or DEFAULT_PRODUCT_STATE
            quantity_value = int(product.get("quantity") or 0)
            grouped_inventory[state_name].append(quantity_value)

        summary_results = [
            ProductInventorySummary(
                state=state_name,
                product_count=len(quantities),
                total_quantity=sum(quantities),
                average_quantity=round(sum(quantities) / len(quantities), 2) if quantities else 0.0,
            )
            for state_name, quantities in grouped_inventory.items()
        ]
        summary_results.sort(key=lambda item: item.state)
        return summary_results

    async def get_expiration_summary(self) -> list[ProductExpirationSummary]:
        """Categorizes products by expiration status.

        Returns:
            list[ProductExpirationSummary]: Expiration status indicators.
        """
        products = await self.repository.get_all_products()
        current_time = datetime.now(timezone.utc)
        status_counts = {EXPIRATION_NO_DATE: 0, EXPIRATION_EXPIRED: 0, EXPIRATION_ACTIVE: 0}

        for product in products:
            expiration_date = _parse_datetime(product.get("expiration_date"))
            if expiration_date is None:
                status_counts[EXPIRATION_NO_DATE] += 1
            elif expiration_date < current_time:
                status_counts[EXPIRATION_EXPIRED] += 1
            else:
                status_counts[EXPIRATION_ACTIVE] += 1

        ordered_statuses = sorted(status_counts.items(), key=lambda item: item[0])
        return [
            ProductExpirationSummary(status=status_name, product_count=product_count)
            for status_name, product_count in ordered_statuses
        ]
