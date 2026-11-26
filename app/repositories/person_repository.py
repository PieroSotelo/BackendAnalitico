"""Data access repository for the person collection."""

import re
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

DEFAULT_COLLECTION = "person"
GEOGRAPHIC_COLLECTION = "ubigeo"


def _build_name_filter(name: str) -> dict[str, Any]:
    """Builds a case-insensitive person name search filter."""
    cleaned_name = re.escape(name)
    return {
        "$or": [
            {"name": {"$regex": cleaned_name, "$options": "i"}},
            {"last_name": {"$regex": cleaned_name, "$options": "i"}},
        ]
    }


def _build_identity_filter(
    document: str | None,
    name: str | None,
    role: str | None,
    geographic_code: str | None = None,
) -> dict[str, Any]:
    """Builds MongoDB query filter for person identity parameters.

    Args:
        document: Exact document number filter.
        name: Name substring search filter.
        role: Role code filter.
        geographic_code: Exact geographic code filter.

    Returns:
        dict[str, Any]: MongoDB query filter dictionary.
    """
    filter_criteria: dict[str, Any] = {}
    if document and document.strip():
        filter_criteria["document_number"] = document.strip()
    if name and name.strip():
        filter_criteria.update(_build_name_filter(name.strip()))
    if role and role.strip():
        filter_criteria["role"] = role.strip()
    if geographic_code and geographic_code.strip():
        filter_criteria["ubigeo_code"] = geographic_code.strip()
    return filter_criteria


def _format_person_record(record: dict[str, Any]) -> dict[str, Any]:
    """Formats raw MongoDB person document for the caller.

    Args:
        record: Raw MongoDB document from the collection.

    Returns:
        dict[str, Any]: Standardized person record dictionary.
    """
    return {
        "_id": str(record.get("_id", "")),
        "name": record.get("name", ""),
        "last_name": record.get("last_name", ""),
        "document": record.get("document_number"),
        "phone": record.get("phone"),
        "email": record.get("email"),
        "street": record.get("street"),
        "ubigeo_code": record.get("ubigeo_code"),
        "role": record.get("role", ""),
    }


class PersonRepository:
    """Provides pure data access operations for persons without business logic."""

    def __init__(
        self,
        database: AsyncIOMotorDatabase,
        collection_name: str = DEFAULT_COLLECTION,
    ) -> None:
        """Initializes the repository with the database and collection.

        Args:
            database: Asynchronous MongoDB database instance.
            collection_name: Name of the target person collection.
        """
        self.collection = database[collection_name]
        self.geographic_collection = database[GEOGRAPHIC_COLLECTION]

    async def get_all_persons(self) -> list[dict[str, Any]]:
        """Retrieves all person records from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of person documents.
        """
        return await self.collection.find().to_list(length=None)

    async def get_all_geographic_codes(self) -> list[dict[str, Any]]:
        """Retrieves all geographic code records.

        Returns:
            list[dict[str, Any]]: Raw list of geographic documents.
        """
        return await self.geographic_collection.find().to_list(length=None)

    async def get_persons_by_identity(
        self,
        document: str | None = None,
        name: str | None = None,
        role: str | None = None,
    ) -> list[dict[str, Any]]:
        """Queries person records matching optional identity or role criteria.

        Args:
            document: Optional exact document number.
            name: Optional name search string.
            role: Optional role code.

        Returns:
            list[dict[str, Any]]: List of matching formatted person records.
        """
        filter_query = _build_identity_filter(document, name, role)
        cursor = self.collection.find(filter_query).sort(
            [("last_name", 1), ("name", 1)]
        )
        raw_records = await cursor.to_list(length=None)
        return [_format_person_record(record) for record in raw_records]
