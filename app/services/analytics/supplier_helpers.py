"""Supplier contact, geography, and response mapping helpers."""

from collections import Counter
from typing import Any

from app.models.supplier_model import (
    GeographicLocationResponse,
    SupplierProvinceSummary,
    SupplierResponse,
)
from app.services.analytics.contact_helpers import (
    get_contact_channels,
    has_non_empty_text,
)

DEFAULT_REGION_NAME = "Sin region"
DEFAULT_PROVINCE_NAME = "Sin provincia"
CONTACT_STATUS_BOTH = "telefono_y_correo"
CONTACT_STATUS_PHONE = "solo_telefono"
CONTACT_STATUS_EMAIL = "solo_correo"
CONTACT_STATUS_NONE = "sin_contacto"
PROFILE_STATUS_COMPLETE = "completo"
PROFILE_STATUS_INCOMPLETE = "incompleto"


def _count_contacts(supplier: dict[str, Any]) -> int:
    """Counts registered contact points for a supplier."""
    contacts = supplier.get("contacts")
    if isinstance(contacts, list):
        return len(contacts)
    return sum(
        bool(supplier.get(field) and str(supplier.get(field)).strip())
        for field in ("phone", "email")
    )


def _classify_supplier_coverage(supplier: dict[str, Any]) -> str:
    """Classifies supplier contact coverage into status categories."""
    has_phone, has_email = get_contact_channels(supplier)
    if has_phone and has_email:
        return CONTACT_STATUS_BOTH
    if has_phone:
        return CONTACT_STATUS_PHONE
    if has_email:
        return CONTACT_STATUS_EMAIL
    return CONTACT_STATUS_NONE


def _is_supplier_profile_complete(supplier: dict[str, Any]) -> bool:
    """Checks whether a supplier has RUC, address, and at least one contact."""
    has_phone, has_email = get_contact_channels(supplier)
    return (
        has_non_empty_text(supplier, "ruc")
        and has_non_empty_text(supplier, "address")
        and (has_phone or has_email)
    )


def _format_supplier_contacts(supplier: dict[str, Any]) -> list[dict[str, str]]:
    """Builds a normalized list of supplier contacts."""
    contacts = supplier.get("contacts")
    if isinstance(contacts, list):
        return contacts
    return [
        {"type": contact_type, "value": str(supplier[field])}
        for field, contact_type in (("phone", "phone"), ("email", "email"))
        if supplier.get(field)
    ]


def _to_supplier_response(
    supplier: dict[str, Any], geographic_mapping: dict[str, dict[str, str]]
) -> SupplierResponse:
    """Maps a raw supplier and its geographic details to a response model."""
    geographic_code = supplier.get("ubigeo_code", "")
    location_info = supplier.get("location") or geographic_mapping.get(geographic_code)
    return SupplierResponse(
        _id=str(supplier.get("_id", "")),
        commercial_name=supplier.get("commercial_name", ""),
        ruc=supplier.get("ruc", ""),
        location=(
            GeographicLocationResponse(**location_info) if location_info else None
        ),
        contacts=_format_supplier_contacts(supplier),
        phone=supplier.get("phone"),
        email=supplier.get("email"),
        address=supplier.get("address"),
        geographic_code=supplier.get("ubigeo_code"),
    )


def _supplier_location(
    supplier: dict[str, Any], geographic_mapping: dict[str, dict[str, str]]
) -> tuple[str, str]:
    """Resolves normalized region and province names for one supplier."""
    geographic_code = supplier.get("ubigeo_code", "")
    geographic_info = geographic_mapping.get(geographic_code, {})
    location = supplier.get("location") or {}
    region = str(
        location.get("region")
        or geographic_info.get("region")
        or DEFAULT_REGION_NAME
    ).strip()
    province = str(
        location.get("province")
        or geographic_info.get("province")
        or DEFAULT_PROVINCE_NAME
    ).strip()
    return region, province


def _matches_province_filters(
    supplier: dict[str, Any],
    geographic_mapping: dict[str, dict[str, str]],
    region_filter: str | None,
    province_filter: str | None,
) -> str | None:
    """Returns the province when a supplier matches both optional filters."""
    supplier_region, supplier_province = _supplier_location(
        supplier, geographic_mapping
    )
    if region_filter and supplier_region.lower() != region_filter:
        return None
    if province_filter and province_filter not in supplier_province.lower():
        return None
    return supplier_province


def _build_province_summary(
    suppliers: list[dict[str, Any]],
    geographic_mapping: dict[str, dict[str, str]],
    region_filter: str | None,
    province_filter: str | None,
    min_suppliers: int | None,
) -> list[SupplierProvinceSummary]:
    """Calculates filtered province counts and creates response models."""
    province_counts = Counter(
        name
        for supplier in suppliers
        if (
            name := _matches_province_filters(
                supplier, geographic_mapping, region_filter, province_filter
            )
        )
    )
    ordered = sorted(province_counts.items(), key=lambda item: (-item[1], item[0]))
    return [
        SupplierProvinceSummary(province=name, supplier_count=count)
        for name, count in ordered
        if min_suppliers is None or count >= min_suppliers
    ]
