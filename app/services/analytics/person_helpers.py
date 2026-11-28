"""Person date, contact, and grouping helpers."""

from collections import Counter
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from app.config.constants import MONTHS_PER_YEAR
from app.models.person_model import (
    PersonRegistrationMonth,
    PersonRegistrationTrend,
    PersonRoleLocationSummary,
)
from app.services.analytics.contact_helpers import get_contact_channels

DEFAULT_ROLE_NAME = "Sin rol"
DEFAULT_DISTRICT_NAME = "Sin distrito"
DEFAULT_LOCATION_NAME = "Sin ubicacion"
DOC_STATUS_PRESENT = "con_documento"
DOC_STATUS_MISSING = "sin_documento"
CONTACT_STATUS_BOTH = "telefono_y_correo"
CONTACT_STATUS_PHONE = "solo_telefono"
CONTACT_STATUS_EMAIL = "solo_correo"
CONTACT_STATUS_NONE = "sin_contacto"
BUSINESS_TIMEZONE = ZoneInfo("America/Lima")


def _shift_month(value: datetime, offset: int) -> datetime:
    """Returns the first day of a month shifted by offset calendar months."""
    month_index = value.year * MONTHS_PER_YEAR + value.month - 1 + offset
    return datetime(
        month_index // MONTHS_PER_YEAR,
        month_index % MONTHS_PER_YEAR + 1,
        1,
        tzinfo=value.tzinfo,
    )


def _classify_person_contact(person: dict[str, Any]) -> str:
    """Classifies a person by the availability of phone and email."""
    phone, email = get_contact_channels(person)
    if phone and email:
        return CONTACT_STATUS_BOTH
    if phone:
        return CONTACT_STATUS_PHONE
    if email:
        return CONTACT_STATUS_EMAIL
    return CONTACT_STATUS_NONE


def _normalize_created_date(raw_date: Any) -> datetime | None:
    """Normalizes a person created_date into the business timezone."""
    if not isinstance(raw_date, datetime):
        return None
    aware = raw_date.replace(tzinfo=timezone.utc) if raw_date.tzinfo is None else raw_date
    return aware.astimezone(BUSINESS_TIMEZONE)


def _resolve_role_and_region(
    person: dict[str, Any], geographic_map: dict[str, dict[str, str]]
) -> tuple[str, str]:
    """Extracts normalized role and region names for a person document."""
    role = str(person.get("role") or "").strip() or DEFAULT_ROLE_NAME
    geographic_code = person.get("ubigeo_code", "")
    raw_region = geographic_map.get(geographic_code, {}).get("region")
    region = str(raw_region).strip() if raw_region else DEFAULT_LOCATION_NAME
    return role, region


def _build_role_location_summary(
    persons: list[dict[str, Any]],
    geographic_map: dict[str, dict[str, str]],
    role_filter: str | None,
    region_filter: str | None,
) -> list[PersonRoleLocationSummary]:
    """Groups people by role and resolved region after applying filters."""
    grouped: Counter[tuple[str, str]] = Counter()
    for person in persons:
        role, region = _resolve_role_and_region(person, geographic_map)
        if role_filter and role != role_filter:
            continue
        if region_filter and region_filter not in region.lower():
            continue
        grouped[(role, region)] += 1
    ordered = sorted(grouped.items(), key=lambda item: (-item[1], item[0]))
    return [
        PersonRoleLocationSummary(role=role, location=region, person_count=count)
        for (role, region), count in ordered
    ]


def _build_registration_trend(
    persons: list[dict[str, Any]], months: int
) -> PersonRegistrationTrend:
    """Builds zero-filled calendar month counts from raw person documents."""
    current_month = datetime.now(BUSINESS_TIMEZONE).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    start_date = _shift_month(current_month, -(months - 1))
    end_date = _shift_month(current_month, 1)
    counts: Counter[tuple[int, int]] = Counter()
    excluded = 0
    for person in persons:
        created = _normalize_created_date(person.get("created_date"))
        if created is None:
            excluded += 1
        elif start_date <= created < end_date:
            counts[(created.year, created.month)] += 1
    periods = [_shift_month(start_date, offset) for offset in range(months)]
    return PersonRegistrationTrend(
        months=[
            PersonRegistrationMonth(
                year=period.year,
                month=period.month,
                period=f"{period.year:04d}-{period.month:02d}",
                person_count=counts.get((period.year, period.month), 0),
            )
            for period in periods
        ],
        excluded_without_created_date=excluded,
    )
