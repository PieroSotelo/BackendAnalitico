"""Data access repository for the supplier collection."""

import re
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

DEFAULT_COLLECTION = "supplier"
UBIGEO_COLLECTION = "ubigeo"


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
        self.ubigeo_collection = database[UBIGEO_COLLECTION]

    async def get_all_suppliers(self) -> list[dict[str, Any]]:
        """Retrieves all supplier documents from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of supplier documents.
        """
        cursor = self.collection.find()
        return await cursor.to_list(length=None)

    async def get_all_ubigeos(self) -> list[dict[str, Any]]:
        """Retrieves all geographic ubigeo records.

        Returns:
            list[dict[str, Any]]: Raw list of ubigeo documents.
        """
        cursor = self.ubigeo_collection.find()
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

    async def get_province_summary(
        self,
        region: str | None = None,
        province: str | None = None,
        min_suppliers: int | None = None,
    ) -> list[dict[str, Any]]:
        """Aggregates suppliers grouped by province applying dynamic filters.

        Args:
            region: Optional filter by region name.
            province: Optional filter by province name (substring or exact).
            min_suppliers: Optional minimum supplier count threshold.

        Returns:
            list[dict[str, Any]]: Aggregated supplier records per province.
        """
        pipeline: list[dict[str, Any]] = [
            {
                "$lookup": {
                    "from": UBIGEO_COLLECTION,
                    "localField": "ubigeo_code",
                    "foreignField": "code",
                    "as": "ubigeo",
                }
            },
            {
                "$unwind": {
                    "path": "$ubigeo",
                    "preserveNullAndEmptyArrays": True,
                }
            },
        ]

        match_conditions: list[dict[str, Any]] = []

        if region and region.strip():
            escaped_region = re.escape(region.strip())
            match_conditions.append(
                {
                    "$or": [
                        {"ubigeo.region": {"$regex": f"^{escaped_region}$", "$options": "i"}},
                        {"location.region": {"$regex": f"^{escaped_region}$", "$options": "i"}},
                    ]
                }
            )

        if province and province.strip():
            escaped_province = re.escape(province.strip())
            match_conditions.append(
                {
                    "$or": [
                        {"ubigeo.province": {"$regex": escaped_province, "$options": "i"}},
                        {"location.province": {"$regex": escaped_province, "$options": "i"}},
                    ]
                }
            )

        if match_conditions:
            if len(match_conditions) == 1:
                pipeline.append({"$match": match_conditions[0]})
            else:
                pipeline.append({"$match": {"$and": match_conditions}})

        pipeline.append(
            {
                "$group": {
                    "_id": {
                        "$ifNull": [
                            "$ubigeo.province",
                            {"$ifNull": ["$location.province", "Sin provincia"]},
                        ]
                    },
                    "supplier_count": {"$sum": 1},
                }
            }
        )

        if min_suppliers is not None and min_suppliers > 0:
            pipeline.append({"$match": {"supplier_count": {"$gte": min_suppliers}}})

        pipeline.append(
            {
                "$sort": {
                    "supplier_count": -1,
                    "_id": 1,
                }
            }
        )

        cursor = self.collection.aggregate(pipeline)
        return await cursor.to_list(length=None)
