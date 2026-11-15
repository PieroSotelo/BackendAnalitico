"""Data access repository for the person collection."""

import re
from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

DEFAULT_COLLECTION = "person"
UBIGEO_COLLECTION = "ubigeo"


def _build_identity_filter(
    document: str | None,
    name: str | None,
    role: str | None,
    ubigeo_code: str | None = None,
) -> dict[str, Any]:
    """Builds MongoDB query filter for person identity parameters.

    Args:
        document: Exact document number filter.
        name: Name substring search filter.
        role: Role code filter.
        ubigeo_code: Exact geographic code filter.

    Returns:
        dict[str, Any]: MongoDB query filter dictionary.
    """
    filter_criteria: dict[str, Any] = {}
    if document and document.strip():
        filter_criteria["document_number"] = document.strip()
    if name and name.strip():
        cleaned_name = re.escape(name.strip())
        filter_criteria["$or"] = [
            {"name": {"$regex": cleaned_name, "$options": "i"}},
            {"last_name": {"$regex": cleaned_name, "$options": "i"}},
        ]
    if role and role.strip():
        filter_criteria["role"] = role.strip()
    if ubigeo_code and ubigeo_code.strip():
        filter_criteria["ubigeo_code"] = ubigeo_code.strip()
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
        self.ubigeo_collection = database[UBIGEO_COLLECTION]

    async def get_all_persons(self) -> list[dict[str, Any]]:
        """Retrieves all person records from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of person documents.
        """
        return await self.collection.find().to_list(length=None)

    async def get_all_ubigeos(self) -> list[dict[str, Any]]:
        """Retrieves all geographic ubigeo records.

        Returns:
            list[dict[str, Any]]: Raw list of ubigeo documents.
        """
        return await self.ubigeo_collection.find().to_list(length=None)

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
        # Sort alphabetically by last name and first name for consistent pagination
        cursor = self.collection.find(filter_query).sort(
            [("last_name", 1), ("name", 1)]
        )
        raw_records = await cursor.to_list(length=None)
        return [_format_person_record(record) for record in raw_records]

    async def get_role_location_summary(
        self, role: str | None = None, region: str | None = None
    ) -> list[dict[str, Any]]:
        """Aggregates persons by role and region after applying optional filters."""
        pipeline: list[dict[str, Any]] = []
        if role and role.strip():
            pipeline.append({"$match": {"role": role.strip()}})

        pipeline.extend(
            [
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
        )
        if region and region.strip():
            pipeline.append(
                {
                    "$match": {
                        "ubigeo.region": {
                            "$regex": f"^{re.escape(region.strip())}$",
                            "$options": "i",
                        }
                    }
                }
            )
        pipeline.extend(
            [
                {
                    "$group": {
                        "_id": {
                            "role": {
                                "$cond": [
                                    {"$eq": [{"$ifNull": ["$role", ""]}, ""]},
                                    "Sin rol",
                                    "$role",
                                ]
                            },
                            "location": {
                                "$cond": [
                                    {
                                        "$eq": [
                                            {
                                                "$ifNull": [
                                                    "$ubigeo.region",
                                                    "",
                                                ]
                                            },
                                            "",
                                        ]
                                    },
                                    "Sin ubicacion",
                                    "$ubigeo.region",
                                ]
                            },
                        },
                        "person_count": {"$sum": 1},
                    }
                },
                {
                    "$sort": {
                        "person_count": -1,
                        "_id.role": 1,
                        "_id.location": 1,
                    }
                },
            ]
        )
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_registration_trend(
        self, start_date: datetime, end_date: datetime
    ) -> dict[str, Any]:
        """Aggregates monthly registrations and counts records with invalid dates."""
        pipeline: list[dict[str, Any]] = [
            {
                "$facet": {
                    "months": [
                        {
                            "$match": {
                                "$and": [
                                    {
                                        "created_date": {
                                            "$gte": start_date,
                                            "$lt": end_date,
                                        }
                                    },
                                    {
                                        "$expr": {
                                            "$eq": [
                                                {"$type": "$created_date"},
                                                "date",
                                            ]
                                        }
                                    },
                                ]
                            }
                        },
                        {
                            "$group": {
                                "_id": {
                                    "$dateTrunc": {
                                        "date": "$created_date",
                                        "unit": "month",
                                        "timezone": "America/Lima",
                                    }
                                },
                                "person_count": {"$sum": 1},
                            }
                        },
                        {
                            "$project": {
                                "_id": 0,
                                "year": {
                                    "$year": {
                                        "date": "$_id",
                                        "timezone": "America/Lima",
                                    }
                                },
                                "month": {
                                    "$month": {
                                        "date": "$_id",
                                        "timezone": "America/Lima",
                                    }
                                },
                                "person_count": 1,
                            }
                        },
                        {"$sort": {"year": 1, "month": 1}},
                    ],
                    "excluded": [
                        {
                            "$match": {
                                "$expr": {
                                    "$ne": [{"$type": "$created_date"}, "date"]
                                }
                            }
                        },
                        {"$count": "count"},
                    ],
                }
            }
        ]
        result = (await self.collection.aggregate(pipeline).to_list(length=1))[0]
        excluded = result["excluded"]
        return {
            "months": result["months"],
            "excluded_without_created_date": excluded[0]["count"] if excluded else 0,
        }
