"""Data access repository for the supplier collection."""

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

DEFAULT_COLLECTION = "supplier"
GEOGRAPHIC_COLLECTION = "ubigeo"


class SupplierRepository:
    """Provides pure data access operations for suppliers without business logic."""

    def __init__(
        self,
        database: AsyncIOMotorDatabase,
        collection_name: str = DEFAULT_COLLECTION,
    ) -> None:
        """Initializes the repository with the database and collections.

        Args:
            database: Asynchronous MongoDB database instance.
            collection_name: Name of the supplier collection.
        """
        self.collection = database[collection_name]
        self.geographic_collection = database[GEOGRAPHIC_COLLECTION]

    async def get_all_suppliers(self) -> list[dict[str, Any]]:
        """Retrieves all supplier documents from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of supplier documents.
        """
        cursor = self.collection.find()
        return await cursor.to_list(length=None)

    async def get_all_geographic_codes(self) -> list[dict[str, Any]]:
        """Retrieves all geographic code records.

        Returns:
            list[dict[str, Any]]: Raw list of geographic documents.
        """
        cursor = self.geographic_collection.find()
        return await cursor.to_list(length=None)

    async def get_suppliers_by_identity(
        self,
        ruc: str | None = None,
        commercial_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """Queries supplier documents matching optional RUC or commercial name.

        Args:
            ruc: Exact RUC identifier filter.
            commercial_name: Case-insensitive commercial name substring.

        Returns:
            list[dict[str, Any]]: Matching supplier records.
        """
        match_criteria: dict[str, Any] = {}
        if ruc and ruc.strip():
            match_criteria["ruc"] = ruc.strip()
        if commercial_name and commercial_name.strip():
            match_criteria["commercial_name"] = {
                "$regex": commercial_name.strip(),
                "$options": "i",
            }

        cursor = self.collection.find(match_criteria).sort(
            [("commercial_name", 1), ("ruc", 1)]
        )
        return await cursor.to_list(length=None)
