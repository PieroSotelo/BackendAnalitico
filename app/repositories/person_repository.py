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
        
        # Limpiamos los parámetros para descartar cadenas vacías enviadas por Swagger
        if document and document.strip():
            match["document_number"] = document.strip()

        if name and name.strip():
            clean_name = name.strip()
            match["$or"] = [
                {"name": {"$regex": clean_name, "$options": "i"}},
                {"last_name": {"$regex": clean_name, "$options": "i"}},
            ]

        if role and role.strip():
            match["role"] = role.strip()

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
        """Cuenta personas agrupandolas por region o provincia consultando la coleccion ubigeo."""

        pipeline = [
            # 1. Cruzar 'person' con 'ubigeo' buscando match por ubigeo_code -> code
            {
                "$lookup": {
                    "from": "ubigeo",
                    "localField": "ubigeo_code",
                    "foreignField": "code",
                    "as": "ubigeo_info",
                }
            },
            # 2. Desenrollar el arreglo de datos del lookup
            {
                "$unwind": {
                    "path": "$ubigeo_info",
                    "preserveNullAndEmptyArrays": False,
                }
            },
            # 3. Mapear location priorizando 'region' o 'province'
            {
                "$project": {
                    "location": {
                        "$ifNull": ["$ubigeo_info.region", "$ubigeo_info.province"],
                    }
                }
            },
            # 4. Excluir valores nulos o vacíos
            {"$match": {"location": {"$nin": [None, ""]}}},
            # 5. Agrupar por location y calcular el total de personas
            {
                "$group": {
                    "_id": "$location",
                    "person_count": {"$sum": 1},
                }
            },
            # 6. Salida limpia para FastAPI / Pydantic
            {"$project": {"_id": 0, "location": "$_id", "person_count": 1}},
            {"$sort": {"person_count": -1, "location": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)