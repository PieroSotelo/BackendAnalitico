"""Analytics service for product business metrics and indicators."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategoryResponse,
    ProductCategorySummary,
    ProductExpirationSummary,
    ProductInventorySummary,
    ProductPriceRangeSummary,
    ProductSupplierResponse,
    ProductSupplierSummary,
)
from app.repositories.product_repository import ProductRepository

DEFAULT_CATEGORY_NAME = "Sin categoria"
DEFAULT_SUPPLIER_NAME = "Sin proveedor"
DEFAULT_SUPPLIER_RUC = "Sin RUC"
DEFAULT_PRODUCT_STATE = "A"
PRICE_LIMIT_TIER_1 = 50.0
PRICE_LIMIT_TIER_2 = 100.0
PRICE_LIMIT_TIER_3 = 500.0
PRICE_RANGE_TIER_1 = "0-49.99"
PRICE_RANGE_TIER_2 = "50-99.99"
PRICE_RANGE_TIER_3 = "100-499.99"
PRICE_RANGE_TIER_4 = "500 a mas"
EXPIRATION_NO_DATE = "sin_fecha"
EXPIRATION_EXPIRED = "vencido"
EXPIRATION_ACTIVE = "vigente"
DEFAULT_EXPIRATION_DAYS = 30


def _parse_datetime(raw_value: Any) -> datetime | None:
    """Parses raw date representations into timezone-aware UTC datetime.

    Args:
        raw_value: Value that may be datetime, BSON date dict, or ISO string.

    Returns:
        datetime | None: Normalized UTC datetime or None if invalid.
    """
    if isinstance(raw_value, datetime):
        return raw_value.replace(tzinfo=timezone.utc) if raw_value.tzinfo is None else raw_value
    # Parse Mongo BSON extended JSON format {$date: timestamp_or_iso}
    if isinstance(raw_value, dict) and "$date" in raw_value:
        date_entry = raw_value["$date"]
        if isinstance(date_entry, (int, float)):
            return datetime.fromtimestamp(date_entry / 1000.0, tz=timezone.utc)
        if isinstance(date_entry, str):
            return datetime.fromisoformat(date_entry.replace("Z", "+00:00"))
    if isinstance(raw_value, str):
        try:
            return datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _resolve_category(product: dict[str, Any], category_mapping: dict[str, dict[str, str]]) -> dict[str, str]:
    """Resolves category metadata for a given product.

    Args:
        product: Raw product document dictionary.
        category_mapping: Preloaded category dictionary keyed by ID.

    Returns:
        dict[str, str]: Category details with name and description.
    """
    category_reference = str(product.get("category_id") or "")
    if category_reference in category_mapping:
        return category_mapping[category_reference]
    embedded = product.get("category")
    if isinstance(embedded, dict) and embedded.get("name"):
        return {"name": embedded["name"], "description": embedded.get("description", "")}
    return {"name": DEFAULT_CATEGORY_NAME, "description": ""}


def _resolve_supplier(product: dict[str, Any], supplier_mapping: dict[str, dict[str, str]]) -> dict[str, str]:
    """Resolves supplier metadata for a given product.

    Args:
        product: Raw product document dictionary.
        supplier_mapping: Preloaded supplier dictionary keyed by ID.

    Returns:
        dict[str, str]: Supplier details with commercial_name and ruc.
    """
    supplier_reference = str(product.get("supplier_id") or "")
    if supplier_reference in supplier_mapping:
        return supplier_mapping[supplier_reference]
    embedded = product.get("supplier")
    if isinstance(embedded, dict) and embedded.get("commercial_name"):
        return {"commercial_name": embedded["commercial_name"], "ruc": embedded.get("ruc", "")}
    return {"commercial_name": DEFAULT_SUPPLIER_NAME, "ruc": DEFAULT_SUPPLIER_RUC}


def _classify_price_tier(price: float) -> str:
    """Classifies unit price into standard pricing tiers.

    Args:
        price: Unit price value.

    Returns:
        str: Descriptive name of the matched price tier.
    """
    if price < PRICE_LIMIT_TIER_1:
        return PRICE_RANGE_TIER_1
    if price < PRICE_LIMIT_TIER_2:
        return PRICE_RANGE_TIER_2
    if price < PRICE_LIMIT_TIER_3:
        return PRICE_RANGE_TIER_3
    return PRICE_RANGE_TIER_4


def _to_expiring_model(
    product: dict[str, Any], expiration_date: datetime,
    category_mapping: dict[str, dict[str, str]], supplier_mapping: dict[str, dict[str, str]],
) -> ExpiringProductResponse:
    """Creates ExpiringProductResponse model instance.

    Args:
        product: Product dictionary.
        expiration_date: Normalized expiration date.
        category_mapping: Category metadata dictionary.
        supplier_mapping: Supplier metadata dictionary.

    Returns:
        ExpiringProductResponse: Populated response model.
    """
    category_info = _resolve_category(product, category_mapping)
    supplier_info = _resolve_supplier(product, supplier_mapping)
    return ExpiringProductResponse(
        _id=str(product.get("_id", "")), name=product.get("name", ""),
        description=product.get("description"), media_unit=product.get("media_unit", ""),
        unit_price=float(product.get("unit_price") or 0.0), quantity=int(product.get("quantity") or 0),
        expiration_date=expiration_date, state=product.get("state") or DEFAULT_PRODUCT_STATE,
        created_date=_parse_datetime(product.get("created_date")),
        updated_date=_parse_datetime(product.get("updated_date")),
        category=ProductCategoryResponse(**category_info), supplier=ProductSupplierResponse(**supplier_info),
    )


class ProductAnalyticsService:
    """Calculates analytics metrics and indicators for products."""

    def __init__(self, repository: ProductRepository) -> None:
        """Initializes the service with a product repository.

        Args:
            repository: Product repository instance for data access.
        """
        self.repository = repository

    async def _get_context_maps(self) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
        """Loads and maps categories and suppliers by identifier.

        Returns:
            tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]: Category and supplier mappings.
        """
        categories = await self.repository.get_all_categories()
        suppliers = await self.repository.get_all_suppliers()

        category_mapping: dict[str, dict[str, str]] = {}
        for category in categories:
            metadata = {
                "name": category.get("name", DEFAULT_CATEGORY_NAME),
                "description": category.get("description", ""),
            }
            category_mapping[str(category.get("_id", ""))] = metadata
            if "id" in category:
                category_mapping[str(category["id"])] = metadata

        supplier_mapping: dict[str, dict[str, str]] = {}
        for supplier in suppliers:
            metadata = {
                "commercial_name": supplier.get("commercial_name", DEFAULT_SUPPLIER_NAME),
                "ruc": supplier.get("ruc", ""),
            }
            supplier_mapping[str(supplier.get("_id", ""))] = metadata
            if "id" in supplier:
                supplier_mapping[str(supplier["id"])] = metadata

        return category_mapping, supplier_mapping

    async def get_category_summary(self) -> list[ProductCategorySummary]:
        """Calculates product counts and average prices per category.

        Returns:
            list[ProductCategorySummary]: Category summary indicators with averages.
        """
        products = await self.repository.get_all_products()
        category_mapping, _ = await self._get_context_maps()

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
        category_mapping, supplier_mapping = await self._get_context_maps()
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
        _, supplier_mapping = await self._get_context_maps()

        grouped_suppliers: dict[tuple[str, str], dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "prices": [], "names": []}
        )
        for product in products:
            supplier_info = _resolve_supplier(product, supplier_mapping)
            key = (supplier_info["commercial_name"], supplier_info.get("ruc") or DEFAULT_SUPPLIER_RUC)
            grouped_suppliers[key]["count"] += 1
            grouped_suppliers[key]["prices"].append(float(product.get("unit_price") or 0.0))
            grouped_suppliers[key]["names"].append(product.get("name", ""))

        summary_results = [
            ProductSupplierSummary(
                supplier_commercial_name=name,
                supplier_ruc=ruc,
                product_count=supplier_metrics["count"],
                average_unit_price=round(
                    sum(supplier_metrics["prices"]) / len(supplier_metrics["prices"]),
                    2,
                )
                if supplier_metrics["prices"]
                else 0.0,
                products=supplier_metrics["names"],
            )
            for (name, ruc), supplier_metrics in grouped_suppliers.items()
        ]
        summary_results.sort(key=lambda item: (-item.product_count, item.supplier_commercial_name))
        return summary_results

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
