"""Data access repository for the person collection."""

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

DEFAULT_COLLECTION = "person"
UBIGEO_COLLECTION = "ubigeo"


def _build_identity_filter(
    document: str | None, name: str | None, role: str | None
) -> dict[str, Any]:
    """Builds MongoDB query filter for person identity parameters."""
    criteria: dict[str, Any] = {}
    if document and document.strip():
        criteria["document_number"] = document.strip()
    if name and name.strip():
        clean_name = name.strip()
        criteria["$or"] = [
            {"name": {"$regex": clean_name, "$options": "i"}},
            {"last_name": {"$regex": clean_name, "$options": "i"}},
        ]
    if role and role.strip():
        criteria["role"] = role.strip()
    return criteria


def _format_person_record(item: dict[str, Any]) -> dict[str, Any]:
    """Formats raw MongoDB person document for the caller."""
    return {
        "_id": str(item.get("_id", "")),
        "name": item.get("name", ""),
        "last_name": item.get("last_name", ""),
        "document": item.get("document_number"),
        "phone": item.get("phone"),
        "email": item.get("email"),
        "street": item.get("street"),
        "ubigeo_code": item.get("ubigeo_code"),
        "role": item.get("role", ""),
    }


class PersonRepository:
    """Provides pure data access operations for persons without business logic."""

    def __init__(
        self,
        database: AsyncIOMotorDatabase,
        collection_name: str = DEFAULT_COLLECTION,
    ) -> None:
        """Initializes the repository with the database and collection."""
        self.collection = database[collection_name]
        self.ubigeo_collection = database[UBIGEO_COLLECTION]

    async def get_all_persons(self) -> list[dict[str, Any]]:
        """Retrieves all person records from the collection."""
        return await self.collection.find().to_list(length=None)

    async def get_all_ubigeos(self) -> list[dict[str, Any]]:
        """Retrieves all geographic ubigeo records."""
        return await self.ubigeo_collection.find().to_list(length=None)

    async def get_persons_by_identity(
        self,
        document: str | None = None,
        name: str | None = None,
        role: str | None = None,
    ) -> list[dict[str, Any]]:
        """Queries person records matching optional identity or role criteria."""
        filter_query = _build_identity_filter(document, name, role)
        cursor = self.collection.find(filter_query).sort(
            [("last_name", 1), ("name", 1)]
        )
        raw_items = await cursor.to_list(length=None)
        return [_format_person_record(item) for item in raw_items]
