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

        # Limpiar parámetros para descartar cadenas vacías de Swagger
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
                    "phone": 1,
                    "email": 1,
                    "street": 1,
                    "ubigeo_code": 1,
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
            # 1. Cruzar 'person' con 'ubigeo' usando ubigeo_code -> code
            {
                "$lookup": {
                    "from": "ubigeo",
                    "localField": "ubigeo_code",
                    "foreignField": "code",
                    "as": "ubigeo_info",
                }
            },
            # 2. Aplanar la lista devuelta por $lookup
            {
                "$unwind": {
                    "path": "$ubigeo_info",
                    "preserveNullAndEmptyArrays": False,
                }
            },
            # 3. Extraer la región o provincia
            {
                "$project": {
                    "location": {
                        "$ifNull": ["$ubigeo_info.region", "$ubigeo_info.province"],
                    }
                }
            },
            # 4. Filtrar vacíos o nulos
            {"$match": {"location": {"$nin": [None, ""]}}},
            # 5. Agrupar y contar personas por ubicación
            {
                "$group": {
                    "_id": "$location",
                    "person_count": {"$sum": 1},
                }
            },
            # 6. Formato final de salida
            {"$project": {"_id": 0, "location": "$_id", "person_count": 1}},
            {"$sort": {"person_count": -1, "location": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_contact_summary(self) -> list[dict[str, Any]]:
        pipeline = [
            {
                "$project": {
                    "has_phone": {"$ne": [{"$ifNull": ["$phone", ""]}, ""]},
                    "has_email": {"$ne": [{"$ifNull": ["$email", ""]}, ""]},
                }
            },
            {
                "$project": {
                    "contact_status": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$and": ["$has_phone", "$has_email"]},
                                    "then": "telefono_y_correo",
                                },
                                {"case": "$has_phone", "then": "solo_telefono"},
                                {"case": "$has_email", "then": "solo_correo"},
                            ],
                            "default": "sin_contacto",
                        }
                    }
                }
            },
            {"$group": {"_id": "$contact_status", "person_count": {"$sum": 1}}},
            {"$project": {"_id": 0, "contact_status": "$_id", "person_count": 1}},
            {"$sort": {"contact_status": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_role_location_summary(self) -> list[dict[str, Any]]:
        pipeline = [
            {
                "$lookup": {
                    "from": "ubigeo",
                    "localField": "ubigeo_code",
                    "foreignField": "code",
                    "as": "ubigeo_info",
                }
            },
            {"$unwind": {"path": "$ubigeo_info", "preserveNullAndEmptyArrays": True}},
            {
                "$group": {
                    "_id": {
                        "role": {"$ifNull": ["$role", "Sin rol"]},
                        "location": {
                            "$ifNull": ["$ubigeo_info.region", "Sin ubicacion"]
                        },
                    },
                    "person_count": {"$sum": 1},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "role": "$_id.role",
                    "location": "$_id.location",
                    "person_count": 1,
                }
            },
            {"$sort": {"person_count": -1, "role": 1, "location": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_document_summary(self) -> list[dict[str, Any]]:
        pipeline = [
            {
                "$project": {
                    "document_status": {
                        "$cond": [
                            {"$ne": [{"$ifNull": ["$document_number", ""]}, ""]},
                            "con_documento",
                            "sin_documento",
                        ]
                    }
                }
            },
            {"$group": {"_id": "$document_status", "person_count": {"$sum": 1}}},
            {"$project": {"_id": 0, "document_status": "$_id", "person_count": 1}},
            {"$sort": {"document_status": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)