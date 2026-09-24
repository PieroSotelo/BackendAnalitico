"""Consultas para el documento maestro person."""

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


class PersonRepository:
    """Ejecuta consultas sobre la coleccion person."""

    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str = "person") -> None:
        self.collection = database[collection_name]

    async def get_persons_by_identity(
        self,
        document: str | None = None,
        name: str | None = None,
        role: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista personas filtradas opcionalmente por identidad o rol."""

        match: dict[str, Any] = {}
        if document:
            match["document_number"] = document
        if name:
            match["$or"] = [
                {"name": {"$regex": name, "$options": "i"}},
                {"last_name": {"$regex": name, "$options": "i"}},
            ]
        if role:
            match["role"] = role

        pipeline = [
            {"$match": match},
            {
                "$project": {
                    "_id": {"$toString": "$_id"},
                    "name": 1,
                    "last_name": 1,
                    "document": "$document_number",
                    "contacts": {"$ifNull": ["$contacts", []]},
                    "addresses": {"$ifNull": ["$addresses", []]},
                    "role": 1,
                }
            },
            {"$sort": {"last_name": 1, "name": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_role_summary(self) -> list[dict[str, Any]]:
        """Cuenta personas agrupandolas por rol."""

        pipeline = [
            {
                "$group": {
                    "_id": {"$ifNull": ["$role", "Sin rol"]},
                    "person_count": {"$sum": 1},
                }
            },
            {"$project": {"_id": 0, "role": "$_id", "person_count": 1}},
            {"$sort": {"person_count": -1, "role": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_location_summary(self) -> list[dict[str, Any]]:
        """Cuenta personas agrupandolas por region o provincia de sus direcciones."""

        pipeline = [
            {"$unwind": {"path": "$addresses", "preserveNullAndEmptyArrays": False}},
            {
                "$project": {
                    "location": {
                        "$ifNull": ["$addresses.region", "$addresses.province"],
                    }
                }
            },
            {"$match": {"location": {"$nin": [None, ""]}}},
            {
                "$group": {
                    "_id": "$location",
                    "person_count": {"$sum": 1},
                }
            },
            {"$project": {"_id": 0, "location": "$_id", "person_count": 1}},
            {"$sort": {"person_count": -1, "location": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)
