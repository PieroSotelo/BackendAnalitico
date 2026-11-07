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


def _parse_datetime(raw_val: Any) -> datetime | None:
    """Parses raw date representations into UTC datetime."""
    if isinstance(raw_val, datetime):
        return raw_val.replace(tzinfo=timezone.utc) if raw_val.tzinfo is None else raw_val
    if isinstance(raw_val, dict) and "$date" in raw_val:
        entry = raw_val["$date"]
        if isinstance(entry, (int, float)):
            return datetime.fromtimestamp(entry / 1000.0, tz=timezone.utc)
        if isinstance(entry, str):
            return datetime.fromisoformat(entry.replace("Z", "+00:00"))
    if isinstance(raw_val, str):
        try:
            return datetime.fromisoformat(raw_val.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _resolve_category(prod: dict[str, Any], cat_map: dict[str, dict[str, str]]) -> dict[str, str]:
    """Resolves category metadata for a given product."""
    cat_ref = str(prod.get("category_id") or "")
    if cat_ref in cat_map:
        return cat_map[cat_ref]
    embedded = prod.get("category")
    if isinstance(embedded, dict) and embedded.get("name"):
        return {"name": embedded["name"], "description": embedded.get("description", "")}
    return {"name": DEFAULT_CATEGORY_NAME, "description": ""}


def _resolve_supplier(prod: dict[str, Any], sup_map: dict[str, dict[str, str]]) -> dict[str, str]:
    """Resolves supplier metadata for a given product."""
    sup_ref = str(prod.get("supplier_id") or "")
    if sup_ref in sup_map:
        return sup_map[sup_ref]
    embedded = prod.get("supplier")
    if isinstance(embedded, dict) and embedded.get("commercial_name"):
        return {"commercial_name": embedded["commercial_name"], "ruc": embedded.get("ruc", "")}
    return {"commercial_name": DEFAULT_SUPPLIER_NAME, "ruc": DEFAULT_SUPPLIER_RUC}


def _classify_price_tier(price: float) -> str:
    """Classifies unit price into standard pricing tiers."""
    if price < PRICE_LIMIT_TIER_1:
        return PRICE_RANGE_TIER_1
    if price < PRICE_LIMIT_TIER_2:
        return PRICE_RANGE_TIER_2
    if price < PRICE_LIMIT_TIER_3:
        return PRICE_RANGE_TIER_3
    return PRICE_RANGE_TIER_4


def _to_expiring_model(
    prod: dict[str, Any],
    exp_date: datetime,
    cat_map: dict[str, dict[str, str]],
    sup_map: dict[str, dict[str, str]],
) -> ExpiringProductResponse:
    """Creates ExpiringProductResponse model instance."""
    cat_info = _resolve_category(prod, cat_map)
    sup_info = _resolve_supplier(prod, sup_map)
    return ExpiringProductResponse(
        _id=str(prod.get("_id", "")),
        name=prod.get("name", ""),
        description=prod.get("description"),
        media_unit=prod.get("media_unit", ""),
        unit_price=float(prod.get("unit_price") or 0.0),
        quantity=int(prod.get("quantity") or 0),
        expiration_date=exp_date,
        state=prod.get("state") or DEFAULT_PRODUCT_STATE,
        created_date=_parse_datetime(prod.get("created_date")),
        updated_date=_parse_datetime(prod.get("updated_date")),
        category=ProductCategoryResponse(**cat_info),
        supplier=ProductSupplierResponse(**sup_info),
    )


class ProductAnalyticsService:
    """Calculates analytics metrics and indicators for products."""

    def __init__(self, repository: ProductRepository) -> None:
        """Initializes the service with a product repository."""
        self.repository = repository

    async def _get_context_maps(self) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
        """Loads and maps categories and suppliers by identifier."""
        categories = await self.repository.get_all_categories()
        suppliers = await self.repository.get_all_suppliers()

        cat_map: dict[str, dict[str, str]] = {}
        for cat in categories:
            meta = {"name": cat.get("name", DEFAULT_CATEGORY_NAME), "description": cat.get("description", "")}
            cat_map[str(cat.get("_id", ""))] = meta
            if "id" in cat:
                cat_map[str(cat["id"])] = meta

        sup_map: dict[str, dict[str, str]] = {}
        for sup in suppliers:
            meta = {"commercial_name": sup.get("commercial_name", DEFAULT_SUPPLIER_NAME), "ruc": sup.get("ruc", "")}
            sup_map[str(sup.get("_id", ""))] = meta
            if "id" in sup:
                sup_map[str(sup["id"])] = meta

        return cat_map, sup_map

    async def get_category_summary(self) -> list[ProductCategorySummary]:
        """Calculates product counts and average prices per category."""
        products = await self.repository.get_all_products()
        cat_map, _ = await self._get_context_maps()

        grouped: dict[str, list[float]] = defaultdict(list)
        for prod in products:
            cat = _resolve_category(prod, cat_map)
            price = float(prod.get("unit_price") or 0.0)
            grouped[cat["name"]].append(price)

        results = [
            ProductCategorySummary(
                category_name=name,
                product_count=len(prices),
                average_unit_price=round(sum(prices) / len(prices), 2) if prices else 0.0,
            )
            for name, prices in grouped.items()
        ]
        results.sort(key=lambda item: (-item.product_count, item.category_name))
        return results

    async def get_products_expiring_soon(
        self, days_ahead: int = DEFAULT_EXPIRATION_DAYS
    ) -> list[ExpiringProductResponse]:
        """Filters products with expiration dates inside the window."""
        products = await self.repository.get_all_products()
        cat_map, sup_map = await self._get_context_maps()
        now = datetime.now(timezone.utc)
        deadline = now + timedelta(days=days_ahead)

        expiring = [
            _to_expiring_model(prod, exp_d, cat_map, sup_map)
            for prod in products
            if (exp_d := _parse_datetime(prod.get("expiration_date"))) and now <= exp_d <= deadline
        ]
        expiring.sort(key=lambda item: (item.expiration_date, item.name))
        return expiring

    async def get_supplier_summary(self) -> list[ProductSupplierSummary]:
        """Calculates product distribution across suppliers."""
        products = await self.repository.get_all_products()
        _, sup_map = await self._get_context_maps()

        grouped: dict[tuple[str, str], dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "prices": [], "names": []}
        )
        for prod in products:
            sup = _resolve_supplier(prod, sup_map)
            key = (sup["commercial_name"], sup.get("ruc") or DEFAULT_SUPPLIER_RUC)
            grouped[key]["count"] += 1
            grouped[key]["prices"].append(float(prod.get("unit_price") or 0.0))
            grouped[key]["names"].append(prod.get("name", ""))

        results = [
            ProductSupplierSummary(
                supplier_commercial_name=name,
                supplier_ruc=ruc,
                product_count=data["count"],
                average_unit_price=round(sum(data["prices"]) / len(data["prices"]), 2) if data["prices"] else 0.0,
                products=data["names"],
            )
            for (name, ruc), data in grouped.items()
        ]
        results.sort(key=lambda item: (-item.product_count, item.supplier_commercial_name))
        return results

    async def get_price_range_summary(self) -> list[ProductPriceRangeSummary]:
        """Classifies products into price ranges and counts occurrences."""
        products = await self.repository.get_all_products()
        counts = {
            PRICE_RANGE_TIER_1: 0,
            PRICE_RANGE_TIER_2: 0,
            PRICE_RANGE_TIER_3: 0,
            PRICE_RANGE_TIER_4: 0,
        }
        for prod in products:
            price = float(prod.get("unit_price") or 0.0)
            counts[_classify_price_tier(price)] += 1

        ordered = sorted(counts.items(), key=lambda item: item[0])
        return [
            ProductPriceRangeSummary(price_range=r, product_count=c)
            for r, c in ordered
        ]

    async def get_inventory_summary(self) -> list[ProductInventorySummary]:
        """Calculates inventory counts and quantities grouped by state."""
        products = await self.repository.get_all_products()
        grouped: dict[str, list[int]] = defaultdict(list)

        for prod in products:
            state = prod.get("state") or DEFAULT_PRODUCT_STATE
            qty = int(prod.get("quantity") or 0)
            grouped[state].append(qty)

        results = [
            ProductInventorySummary(
                state=state,
                product_count=len(quantities),
                total_quantity=sum(quantities),
                average_quantity=round(sum(quantities) / len(quantities), 2) if quantities else 0.0,
            )
            for state, quantities in grouped.items()
        ]
        results.sort(key=lambda item: item.state)
        return results

    async def get_expiration_summary(self) -> list[ProductExpirationSummary]:
        """Categorizes products by expiration status."""
        products = await self.repository.get_all_products()
        now = datetime.now(timezone.utc)
        counts = {EXPIRATION_NO_DATE: 0, EXPIRATION_EXPIRED: 0, EXPIRATION_ACTIVE: 0}

        for prod in products:
            exp_date = _parse_datetime(prod.get("expiration_date"))
            if exp_date is None:
                counts[EXPIRATION_NO_DATE] += 1
            elif exp_date < now:
                counts[EXPIRATION_EXPIRED] += 1
            else:
                counts[EXPIRATION_ACTIVE] += 1

        ordered = sorted(counts.items(), key=lambda item: item[0])
        return [
            ProductExpirationSummary(status=s, product_count=c)
            for s, c in ordered
        ]
