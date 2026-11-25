"""Analytics service for supplier business metrics and indicators."""

from collections import Counter
from typing import Any

from app.models.supplier_model import (
    SupplierCompletenessSummary,
    SupplierContactCoverageSummary,
    SupplierContactsSummary,
    SupplierProvinceSummary,
    SupplierRegionSummary,
    SupplierResponse,
    UbigeoResponse,
)
from app.repositories.supplier_repository import SupplierRepository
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
    """Counts registered contact points for a supplier.

    Args:
        supplier: Raw supplier document dictionary.

    Returns:
        int: Total number of identifiable contact methods.
    """
    contacts_list = supplier.get("contacts")
    if isinstance(contacts_list, list):
        return len(contacts_list)
    total_contacts = 0
    if supplier.get("phone") and str(supplier.get("phone")).strip():
        total_contacts += 1
    if supplier.get("email") and str(supplier.get("email")).strip():
        total_contacts += 1
    return total_contacts


def _classify_supplier_coverage(supplier: dict[str, Any]) -> str:
    """Classifies supplier contact coverage into status categories.

    Args:
        supplier: Raw supplier document dictionary.

    Returns:
        str: Contact coverage status string.
    """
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
    """Builds standard contact list structure for a supplier.

    Args:
        supplier: Raw supplier document dictionary.

    Returns:
        list[dict[str, str]]: Normalized list of contact objects.
    """
    contacts_list = supplier.get("contacts")
    if isinstance(contacts_list, list):
        return contacts_list
    normalized_contacts: list[dict[str, str]] = []
    if supplier.get("phone"):
        normalized_contacts.append({"type": "phone", "value": str(supplier.get("phone"))})
    if supplier.get("email"):
        normalized_contacts.append({"type": "email", "value": str(supplier.get("email"))})
    return normalized_contacts


def _to_supplier_response(
    supplier: dict[str, Any], geographic_mapping: dict[str, dict[str, str]]
) -> SupplierResponse:
    """Constructs SupplierResponse model from document and geographic map.

    Args:
        supplier: Raw supplier document.
        geographic_mapping: Preloaded ubigeo details by code.

    Returns:
        SupplierResponse: Populated response model.
    """
    ubigeo_code = supplier.get("ubigeo_code", "")
    # Fallback to preloaded catalog metadata when embedded location is absent
    geo_location = geographic_mapping.get(ubigeo_code)
    location_info = supplier.get("location") or geo_location
    return SupplierResponse(
        _id=str(supplier.get("_id", "")),
        commercial_name=supplier.get("commercial_name", ""),
        ruc=supplier.get("ruc", ""),
        location=UbigeoResponse(**location_info) if location_info else None,
        contacts=_format_supplier_contacts(supplier),
        phone=supplier.get("phone"),
        email=supplier.get("email"),
        address=supplier.get("address"),
        ubigeo_code=supplier.get("ubigeo_code"),
    )


class SupplierAnalyticsService:
    """Calculates analytics metrics and indicators for suppliers."""

    def __init__(self, repository: SupplierRepository) -> None:
        """Initializes the service with a supplier repository.

        Args:
            repository: Supplier repository instance for data access.
        """
        self.repository = repository

    async def _get_geographic_map(self) -> dict[str, dict[str, str]]:
        """Loads and indexes geographic information by code.

        Returns:
            dict[str, dict[str, str]]: Mapping of geographic code to location details.
        """
        geographic_records = await self.repository.get_all_geographic_codes()
        return {
            record.get("code", ""): {
                "region": record.get("region", DEFAULT_REGION_NAME),
                "province": record.get("province", DEFAULT_PROVINCE_NAME),
                "district": record.get("district", ""),
            }
            for record in geographic_records
            if record.get("code")
        }

    async def get_region_distribution(self) -> list[SupplierRegionSummary]:
        """Calculates supplier count grouped by region.

        Returns:
            list[SupplierRegionSummary]: Regional supplier counts and breakdown.
        """
        suppliers = await self.repository.get_all_suppliers()
        geographic_mapping = await self._get_geographic_map()

        region_counter: Counter[str] = Counter()
        for supplier in suppliers:
            ubigeo_code = supplier.get("ubigeo_code", "")
            location_dict = supplier.get("location") or {}
            geo_region = geographic_mapping.get(ubigeo_code, {}).get("region")
            region_name = geo_region or location_dict.get("region") or DEFAULT_REGION_NAME
            region_counter[region_name] += 1

        ordered_regions = sorted(region_counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            SupplierRegionSummary(region=region_name, supplier_count=count)
            for region_name, count in ordered_regions
        ]

    async def get_contacts_distribution(self) -> list[SupplierContactsSummary]:
        """Calculates supplier count grouped by number of contact channels.

        Returns:
            list[SupplierContactsSummary]: Distribution grouped by contact count.
        """
        suppliers = await self.repository.get_all_suppliers()
        contacts_counter: Counter[int] = Counter()

        for supplier in suppliers:
            contact_count = _count_contacts(supplier)
            contacts_counter[contact_count] += 1

        ordered_counts = sorted(contacts_counter.items(), key=lambda item: item[0])
        return [
            SupplierContactsSummary(contacts_count=contact_count, supplier_count=count)
            for contact_count, count in ordered_counts
        ]

    async def get_suppliers(
        self,
        ruc: str | None = None,
        commercial_name: str | None = None,
    ) -> list[SupplierResponse]:
        """Queries suppliers with resolved location and contacts.

        Args:
            ruc: Exact RUC filter.
            commercial_name: Commercial name search string.

        Returns:
            list[SupplierResponse]: List of validated supplier responses.
        """
        raw_suppliers = await self.repository.get_suppliers_by_identity(ruc, commercial_name)
        geographic_mapping = await self._get_geographic_map()
        return [_to_supplier_response(supplier, geographic_mapping) for supplier in raw_suppliers]

    async def get_contact_coverage_summary(self) -> list[SupplierContactCoverageSummary]:
        """Calculates supplier distribution by contact channel presence.

        Returns:
            list[SupplierContactCoverageSummary]: Breakdown of contact channel availability.
        """
        suppliers = await self.repository.get_all_suppliers()
        status_counter: Counter[str] = Counter()

        for supplier in suppliers:
            status_name = _classify_supplier_coverage(supplier)
            status_counter[status_name] += 1

        ordered_statuses = sorted(status_counter.items(), key=lambda item: item[0])
        return [
            SupplierContactCoverageSummary(contact_status=status_name, supplier_count=count)
            for status_name, count in ordered_statuses
        ]

    async def get_province_summary(
        self,
        region: str | None = None,
        province: str | None = None,
        min_suppliers: int | None = None,
    ) -> list[SupplierProvinceSummary]:
        """Calculates supplier count grouped by province with optional dynamic filters.

        Args:
            region: Optional filter by geographical region.
            province: Optional filter by province name.
            min_suppliers: Optional minimum supplier count threshold.

        Returns:
            list[SupplierProvinceSummary]: Breakdown of supplier counts by province.
        """
        suppliers = await self.repository.get_all_suppliers()
        geographic_mapping = await self._get_geographic_map()
        region_filter = region.strip().lower() if region and region.strip() else None
        province_filter = province.strip().lower() if province and province.strip() else None

        province_counter: Counter[str] = Counter()
        for supplier in suppliers:
            geo = geographic_mapping.get(supplier.get("ubigeo_code", ""), {})
            loc = supplier.get("location") or {}
            sup_region = str(loc.get("region") or geo.get("region") or DEFAULT_REGION_NAME).strip()
            sup_province = str(loc.get("province") or geo.get("province") or DEFAULT_PROVINCE_NAME).strip()
            if region_filter and sup_region.lower() != region_filter:
                continue
            if province_filter and province_filter not in sup_province.lower():
                continue
            province_counter[sup_province] += 1

        ordered = sorted(province_counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            SupplierProvinceSummary(province=prov_name, supplier_count=count)
            for prov_name, count in ordered
            if min_suppliers is None or count >= min_suppliers
        ]

    async def get_completeness_summary(self) -> list[SupplierCompletenessSummary]:
        """Calculates profile completeness metric for suppliers.

        Returns:
            list[SupplierCompletenessSummary]: Complete vs incomplete profile status counts.
        """
        suppliers = await self.repository.get_all_suppliers()
        profile_counter: Counter[str] = Counter()

        for supplier in suppliers:
            status_name = (
                PROFILE_STATUS_COMPLETE
                if _is_supplier_profile_complete(supplier)
                else PROFILE_STATUS_INCOMPLETE
            )
            profile_counter[status_name] += 1

        ordered_profiles = sorted(profile_counter.items(), key=lambda item: item[0])
        return [
            SupplierCompletenessSummary(profile_status=status_name, supplier_count=count)
            for status_name, count in ordered_profiles
        ]
