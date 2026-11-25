"""Shared contact channel helpers for analytics services."""

from typing import Any


def has_non_empty_text(record: dict[str, Any], field: str) -> bool:
    """Checks whether a dictionary field contains a non-empty string value."""
    value = record.get(field)
    return bool(value and str(value).strip())


def get_contact_channels(record: dict[str, Any]) -> tuple[bool, bool]:
    """Returns availability flags for phone and email fields."""
    return (
        has_non_empty_text(record, "phone"),
        has_non_empty_text(record, "email"),
    )
