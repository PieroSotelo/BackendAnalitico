"""Shared geographic lookup helpers for analytics services."""

from typing import Any


async def load_geographic_map(
    repository: Any,
    default_region: str = "",
    default_province: str = "",
    default_district: str = "",
) -> dict[str, dict[str, str]]:
    """Loads and indexes geographic records by their ubigeo code.

    Args:
        repository: Repository providing ``get_all_geographic_codes``.
        default_region: Fallback value when ``region`` is absent.
        default_province: Fallback value when ``province`` is absent.
        default_district: Fallback value when ``district`` is absent.

    Returns:
        dict[str, dict[str, str]]: Geographic details keyed by code.
    """
    records = await repository.get_all_geographic_codes()
    return {
        record["code"]: {
            "region": record.get("region", default_region),
            "province": record.get("province", default_province),
            "district": record.get("district", default_district),
        }
        for record in records
        if record.get("code")
    }
