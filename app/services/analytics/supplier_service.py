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
    contacts_val = supplier.get("contacts")
    if isinstance(contacts_val, list):
        return len(contacts_val)
    count = 0
    if supplier.get("phone") and str(supplier.get("phone")).strip():
        count += 1
    if supplier.get("email") and str(supplier.get("email")).strip():
        count += 1
    return count


def _classify_supplier_coverage(supplier: dict[str, Any]) -> str:
    """Classifies supplier contact coverage into status categories."""
    has_phone = bool(supplier.get("phone") and str(supplier.get("phone")).strip())
    has_email = bool(supplier.get("email") and str(supplier.get("email")).strip())
    if has_phone and has_email:
        return CONTACT_STATUS_BOTH
    if has_phone:
        return CONTACT_STATUS_PHONE
    if has_email:
        return CONTACT_STATUS_EMAIL
    return CONTACT_STATUS_NONE


def _format_supplier_contacts(sup: dict[str, Any]) -> list[dict[str, str]]:
    """Builds standard contact list structure for a supplier."""
    contacts = sup.get("contacts")
    if isinstance(contacts, list):
        return contacts
    res: list[dict[str, str]] = []
    if sup.get("phone"):
        res.append({"type": "phone", "value": sup.get("phone")})
    if sup.get("email"):
        res.append({"type": "email", "value": sup.get("email")})
    return res


def _to_supplier_response(
    sup: dict[str, Any], ubigeo_map: dict[str, dict[str, str]]
) -> SupplierResponse:
    """Constructs SupplierResponse model from document and ubigeo map."""
    code = sup.get("ubigeo_code", "")
    loc = sup.get("location") or (ubigeo_map[code] if code in ubigeo_map else None)
    return SupplierResponse(
        _id=str(sup.get("_id", "")),
        commercial_name=sup.get("commercial_name", ""),
        ruc=sup.get("ruc", ""),
        location=UbigeoResponse(**loc) if loc else None,
        contacts=_format_supplier_contacts(sup),
        phone=sup.get("phone"),
        email=sup.get("email"),
        address=sup.get("address"),
        ubigeo_code=sup.get("ubigeo_code"),
    )


class SupplierAnalyticsService:
    """Calculates analytics metrics and indicators for suppliers."""

    def __init__(self, repository: SupplierRepository) -> None:
        """Initializes the service with a supplier repository."""
        self.repository = repository

    async def _get_ubigeo_map(self) -> dict[str, dict[str, str]]:
        """Loads and indexes ubigeo information by code."""
        ubigeos = await self.repository.get_all_ubigeos()
        return {
            u.get("code", ""): {
                "region": u.get("region", DEFAULT_REGION_NAME),
                "province": u.get("province", DEFAULT_PROVINCE_NAME),
                "district": u.get("district", ""),
            }
            for u in ubigeos
            if u.get("code")
        }

    async def get_region_distribution(self) -> list[SupplierRegionSummary]:
        """Calculates supplier count grouped by region."""
        suppliers = await self.repository.get_all_suppliers()
        ubigeo_map = await self._get_ubigeo_map()

        counter: Counter[str] = Counter()
        for sup in suppliers:
            code = sup.get("ubigeo_code", "")
            loc = sup.get("location") or {}
            reg = ubigeo_map.get(code, {}).get("region") or loc.get("region") or DEFAULT_REGION_NAME
            counter[reg] += 1

        ordered = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            SupplierRegionSummary(region=region, supplier_count=count)
            for region, count in ordered
        ]

    async def get_contacts_distribution(self) -> list[SupplierContactsSummary]:
        """Calculates supplier count grouped by number of contact channels."""
        suppliers = await self.repository.get_all_suppliers()
        counter: Counter[int] = Counter()

        for sup in suppliers:
            cnt = _count_contacts(sup)
            counter[cnt] += 1

        ordered = sorted(counter.items(), key=lambda item: item[0])
        return [
            SupplierContactsSummary(contacts_count=cnt, supplier_count=count)
            for cnt, count in ordered
        ]

    async def get_suppliers(
        self,
        ruc: str | None = None,
        commercial_name: str | None = None,
    ) -> list[SupplierResponse]:
        """Queries suppliers with resolved location and contacts."""
        raw_items = await self.repository.get_suppliers_by_identity(ruc, commercial_name)
        ubigeo_map = await self._get_ubigeo_map()
        return [_to_supplier_response(sup, ubigeo_map) for sup in raw_items]

    async def get_contact_coverage_summary(self) -> list[SupplierContactCoverageSummary]:
        """Calculates supplier distribution by contact channel presence."""
        suppliers = await self.repository.get_all_suppliers()
        counter: Counter[str] = Counter()

        for sup in suppliers:
            status = _classify_supplier_coverage(sup)
            counter[status] += 1

        ordered = sorted(counter.items(), key=lambda item: item[0])
        return [
            SupplierContactCoverageSummary(contact_status=st, supplier_count=cnt)
            for st, cnt in ordered
        ]

    async def get_province_summary(self) -> list[SupplierProvinceSummary]:
        """Calculates supplier count grouped by province."""
        suppliers = await self.repository.get_all_suppliers()
        ubigeo_map = await self._get_ubigeo_map()

        counter: Counter[str] = Counter()
        for sup in suppliers:
            code = sup.get("ubigeo_code", "")
            loc = sup.get("location") or {}
            prov = ubigeo_map.get(code, {}).get("province") or loc.get("province") or DEFAULT_PROVINCE_NAME
            counter[prov] += 1

        ordered = sorted(counter.items(), key=lambda item: (-item[1], item[0]))
        return [
            SupplierProvinceSummary(province=province, supplier_count=count)
            for province, count in ordered
        ]

    async def get_completeness_summary(self) -> list[SupplierCompletenessSummary]:
        """Calculates profile completeness metric for suppliers."""
        suppliers = await self.repository.get_all_suppliers()
        counter: Counter[str] = Counter()

        for sup in suppliers:
            has_ruc = bool(sup.get("ruc") and str(sup.get("ruc")).strip())
            has_address = bool(sup.get("address") and str(sup.get("address")).strip())
            has_contact = bool(
                (sup.get("phone") and str(sup.get("phone")).strip())
                or (sup.get("email") and str(sup.get("email")).strip())
            )
            is_complete = has_ruc and has_address and has_contact
            status = PROFILE_STATUS_COMPLETE if is_complete else PROFILE_STATUS_INCOMPLETE
            counter[status] += 1

        ordered = sorted(counter.items(), key=lambda item: item[0])
        return [
            SupplierCompletenessSummary(profile_status=status, supplier_count=count)
            for status, count in ordered
        ]
