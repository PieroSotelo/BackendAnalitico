"""Shared contact channel helpers for analytics services."""

from typing import Any

CONTACT_STATUS_BOTH = "telefono_y_correo"
CONTACT_STATUS_PHONE = "solo_telefono"
CONTACT_STATUS_EMAIL = "solo_correo"
CONTACT_STATUS_NONE = "sin_contacto"


def has_non_empty_text(record: dict[str, Any], field: str) -> bool:
    """Checks whether a dictionary field contains a non-empty string value.

    Args:
        record: Source dictionary containing entity fields.
        field: Key name to inspect for non-empty text.

    Returns:
        bool: True when the field holds non-whitespace text.
    """
    value = record.get(field)
    return bool(value and str(value).strip())


def get_contact_channels(record: dict[str, Any]) -> tuple[bool, bool]:
    """Returns availability flags for phone and email fields.

    Args:
        record: Raw person or supplier dictionary.

    Returns:
        tuple[bool, bool]: Flags indicating phone and email presence.
    """
    return (
        has_non_empty_text(record, "phone"),
        has_non_empty_text(record, "email"),
    )


def classify_contact_status(record: dict[str, Any]) -> str:
    """Classifies a record by the availability of phone and email channels.

    Args:
        record: Raw person or supplier dictionary containing contact fields.

    Returns:
        str: Contact availability status label.
    """
    has_phone, has_email = get_contact_channels(record)
    if has_phone and has_email:
        return CONTACT_STATUS_BOTH
    if has_phone:
        return CONTACT_STATUS_PHONE
    if has_email:
        return CONTACT_STATUS_EMAIL
    return CONTACT_STATUS_NONE
