"""Analytics service for supplier business metrics and indicators."""

from collections import Counter

from app.models.supplier_model import (
    SupplierCompletenessSummary,
    SupplierContactCoverageSummary,
    SupplierContactsSummary,
    SupplierProvinceSummary,
    SupplierRegionSummary,
    SupplierResponse,
)
from app.repositories.supplier_repository import SupplierRepository
from app.services.analytics.supplier_helpers import (
    DEFAULT_PROVINCE_NAME,
    DEFAULT_REGION_NAME,
    PROFILE_STATUS_COMPLETE,
    PROFILE_STATUS_INCOMPLETE,
    _classify_supplier_coverage,
    _count_contacts,
    _build_province_summary,
    _is_supplier_profile_complete,
    _to_supplier_response,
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
            dict[str, dict[str, str]]: Geographic details keyed by code.
        """
        records = await self.repository.get_all_geographic_codes()
        return {
            record["code"]: {
                "region": record.get("region", DEFAULT_REGION_NAME),
                "province": record.get("province", DEFAULT_PROVINCE_NAME),
                "district": record.get("district", ""),
            }
            for record in records
            if record.get("code")
        }

    async def get_region_distribution(self) -> list[SupplierRegionSummary]:
        """Calculates supplier count grouped by region.

        Returns:
            list[SupplierRegionSummary]: Regional supplier counts.
        """
        suppliers = await self.repository.get_all_suppliers()
        geographic_mapping = await self._get_geographic_map()
        region_counter: Counter[str] = Counter()
        for supplier in suppliers:
            geographic_code = supplier.get("ubigeo_code", "")
            location = supplier.get("location") or {}
            region = (
                geographic_mapping.get(geographic_code, {}).get("region")
                or location.get("region")
                or DEFAULT_REGION_NAME
            )
            region_counter[region] += 1

        ordered = sorted(region_counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            SupplierRegionSummary(region=region, supplier_count=count)
            for region, count in ordered
        ]

    async def get_contacts_distribution(self) -> list[SupplierContactsSummary]:
        """Calculates supplier count grouped by number of contact channels.

        Returns:
            list[SupplierContactsSummary]: Distribution grouped by contact count.
        """
        suppliers = await self.repository.get_all_suppliers()
        contacts_counter = Counter(_count_contacts(supplier) for supplier in suppliers)
        return [
            SupplierContactsSummary(
                contacts_count=contact_count, supplier_count=count
            )
            for contact_count, count in sorted(contacts_counter.items())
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
            list[SupplierResponse]: Validated supplier response models.
        """
        raw_suppliers = await self.repository.get_suppliers_by_identity(
            ruc, commercial_name
        )
        geographic_mapping = await self._get_geographic_map()
        return [
            _to_supplier_response(supplier, geographic_mapping)
            for supplier in raw_suppliers
        ]

    async def get_contact_coverage_summary(
        self,
    ) -> list[SupplierContactCoverageSummary]:
        """Calculates supplier distribution by contact channel presence.

        Returns:
            list[SupplierContactCoverageSummary]: Contact availability breakdown.
        """
        suppliers = await self.repository.get_all_suppliers()
        status_counter = Counter(
            _classify_supplier_coverage(supplier) for supplier in suppliers
        )
        return [
            SupplierContactCoverageSummary(
                contact_status=status, supplier_count=count
            )
            for status, count in sorted(status_counter.items())
        ]

    async def get_province_summary(
        self,
        region: str | None = None,
        province: str | None = None,
        min_suppliers: int | None = None,
    ) -> list[SupplierProvinceSummary]:
        """Calculates supplier counts by province with optional filters.

        Args:
            region: Optional geographical region filter.
            province: Optional province name filter.
            min_suppliers: Optional minimum count threshold.

        Returns:
            list[SupplierProvinceSummary]: Provincial supplier counts.
        """
        suppliers = await self.repository.get_all_suppliers()
        geographic_mapping = await self._get_geographic_map()
        region_filter = region.strip().lower() if region and region.strip() else None
        province_filter = (
            province.strip().lower() if province and province.strip() else None
        )
        return _build_province_summary(
            suppliers,
            geographic_mapping,
            region_filter,
            province_filter,
            min_suppliers,
        )

    async def get_completeness_summary(self) -> list[SupplierCompletenessSummary]:
        """Calculates supplier profile completeness counts.

        Returns:
            list[SupplierCompletenessSummary]: Complete and incomplete profiles.
        """
        suppliers = await self.repository.get_all_suppliers()
        statuses = Counter(
            PROFILE_STATUS_COMPLETE
            if _is_supplier_profile_complete(supplier)
            else PROFILE_STATUS_INCOMPLETE
            for supplier in suppliers
        )
        return [
            SupplierCompletenessSummary(profile_status=status, supplier_count=count)
            for status, count in sorted(statuses.items())
        ]
