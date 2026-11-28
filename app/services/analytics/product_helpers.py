"""Product date, relationship, and response-mapping helpers."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from app.models.product_model import (
    ExpiringProductResponse,
    ProductCategoryResponse,
    ProductSupplierSummary,
    ProductSupplierResponse,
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
MILLISECONDS_PER_SECOND = 1000.0


async def _load_context_maps(
    repository: ProductRepository,
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Loads category and supplier names keyed by their identifiers."""
    categories = await repository.get_all_categories()
    suppliers = await repository.get_all_suppliers()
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


def _parse_embedded_date(raw_value: Any) -> datetime | None:
    """Parses a date value stored in MongoDB extended JSON format."""
    if not isinstance(raw_value, dict) or "$date" not in raw_value:
        return None
    date_entry = raw_value["$date"]
    if isinstance(date_entry, (int, float)):
        return datetime.fromtimestamp(
            date_entry / MILLISECONDS_PER_SECOND, tz=timezone.utc
        )
    if isinstance(date_entry, str):
        try:
            return datetime.fromisoformat(date_entry.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _parse_datetime(raw_value: Any) -> datetime | None:
    """Normalizes raw date representations to timezone-aware UTC datetime."""
    if isinstance(raw_value, datetime):
        return (
            raw_value.replace(tzinfo=timezone.utc)
            if raw_value.tzinfo is None
            else raw_value
        )
    if isinstance(raw_value, dict):
        return _parse_embedded_date(raw_value)
    if isinstance(raw_value, str):
        try:
            return datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _resolve_category(
    product: dict[str, Any], category_mapping: dict[str, dict[str, str]]
) -> dict[str, str]:
    """Resolves category metadata from a lookup map or embedded document."""
    category_reference = str(product.get("category_id") or "")
    if category_reference in category_mapping:
        return category_mapping[category_reference]
    embedded = product.get("category")
    if isinstance(embedded, dict) and embedded.get("name"):
        return {
            "name": embedded["name"],
            "description": embedded.get("description", ""),
        }
    return {"name": DEFAULT_CATEGORY_NAME, "description": ""}


def _resolve_supplier(
    product: dict[str, Any], supplier_mapping: dict[str, dict[str, str]]
) -> dict[str, str]:
    """Resolves supplier metadata from a lookup map or embedded document."""
    supplier_reference = str(product.get("supplier_id") or "")
    if supplier_reference in supplier_mapping:
        return supplier_mapping[supplier_reference]
    embedded = product.get("supplier")
    if isinstance(embedded, dict) and embedded.get("commercial_name"):
        return {
            "commercial_name": embedded["commercial_name"],
            "ruc": embedded.get("ruc", ""),
        }
    return {
        "commercial_name": DEFAULT_SUPPLIER_NAME,
        "ruc": DEFAULT_SUPPLIER_RUC,
    }


def _classify_price_tier(price: float) -> str:
    """Classifies a unit price into one of the defined ranges."""
    if price < PRICE_LIMIT_TIER_1:
        return PRICE_RANGE_TIER_1
    if price < PRICE_LIMIT_TIER_2:
        return PRICE_RANGE_TIER_2
    if price < PRICE_LIMIT_TIER_3:
        return PRICE_RANGE_TIER_3
    return PRICE_RANGE_TIER_4


def _to_expiring_model(
    product: dict[str, Any],
    expiration_date: datetime,
    category_mapping: dict[str, dict[str, str]],
    supplier_mapping: dict[str, dict[str, str]],
) -> ExpiringProductResponse:
    """Maps a product record to its expiring-product response."""
    category_info = _resolve_category(product, category_mapping)
    supplier_info = _resolve_supplier(product, supplier_mapping)
    return ExpiringProductResponse(
        _id=str(product.get("_id", "")),
        name=product.get("name", ""),
        description=product.get("description"),
        media_unit=product.get("media_unit", ""),
        unit_price=float(product.get("unit_price") or 0.0),
        quantity=int(product.get("quantity") or 0),
        expiration_date=expiration_date,
        state=product.get("state") or DEFAULT_PRODUCT_STATE,
        created_date=_parse_datetime(product.get("created_date")),
        updated_date=_parse_datetime(product.get("updated_date")),
        category=ProductCategoryResponse(**category_info),
        supplier=ProductSupplierResponse(**supplier_info),
    )


def _build_supplier_summary(
    products: list[dict[str, Any]],
    supplier_mapping: dict[str, dict[str, str]],
) -> list[ProductSupplierSummary]:
    """Calculates product counts and prices grouped by supplier."""
    grouped: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "prices": [], "names": []}
    )
    for product in products:
        supplier = _resolve_supplier(product, supplier_mapping)
        key = (
            supplier["commercial_name"],
            supplier.get("ruc") or DEFAULT_SUPPLIER_RUC,
        )
        grouped[key]["count"] += 1
        grouped[key]["prices"].append(float(product.get("unit_price") or 0.0))
        grouped[key]["names"].append(product.get("name", ""))

    summaries = [
        _to_supplier_summary(name, ruc, metrics)
        for (name, ruc), metrics in grouped.items()
    ]
    return sorted(
        summaries,
        key=lambda item: (-item.product_count, item.supplier_commercial_name),
    )


def _to_supplier_summary(
    name: str, ruc: str, metrics: dict[str, Any]
) -> ProductSupplierSummary:
    """Converts supplier aggregate values into the public response model."""
    prices = metrics["prices"]
    return ProductSupplierSummary(
        supplier_commercial_name=name,
        supplier_ruc=ruc,
        product_count=metrics["count"],
        average_unit_price=round(sum(prices) / len(prices), 2) if prices else 0.0,
        products=metrics["names"],
    )
