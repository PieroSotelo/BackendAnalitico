"""Consultas de agregacion para el documento maestro supplier."""

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


class SupplierRepository:
    """Ejecuta consultas analiticas sin contener reglas de presentacion."""

    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str = "supplier") -> None:
        self.collection = database[collection_name]

    async def get_supplier_distribution_by_region(self) -> list[dict[str, Any]]:
        """Cuenta proveedores agrupandolos por location.region o cruzando con ubigeo."""

        pipeline = [
            {
                "$lookup": {
                    "from": "ubigeo",
                    "localField": "ubigeo_code",
                    "foreignField": "code",
                    "as": "ubigeo_info",
                }
            },
            {
                "$unwind": {
                    "path": "$ubigeo_info",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {
                "$project": {
                    "region": {
                        "$ifNull": [
                            "$ubigeo_info.region",
                            {"$ifNull": ["$location.region", "Sin region"]},
                        ]
                    },
                }
            },
            {
                "$group": {
                    "_id": "$region",
                    "supplier_count": {"$sum": 1},
                }
            },
            {"$project": {"_id": 0, "region": "$_id", "supplier_count": 1}},
            {"$sort": {"supplier_count": -1, "region": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_supplier_distribution_by_contacts(self) -> list[dict[str, Any]]:
        """Cuenta proveedores segun sus medios de contacto registrados."""

        pipeline = [
            {
                "$project": {
                    "contacts_count": {
                        "$cond": {
                            "if": {"$isArray": "$contacts"},
                            "then": {"$size": "$contacts"},
                            "else": {
                                "$size": {
                                    "$filter": {
                                        "input": ["$phone", "$email"],
                                        "as": "c",
                                        "cond": {
                                            "$and": [
                                                {"$ne": ["$$c", None]},
                                                {"$ne": ["$$c", ""]},
                                            ]
                                        },
                                    }
                                }
                            },
                        }
                    }
                }
            },
            {
                "$group": {
                    "_id": "$contacts_count",
                    "supplier_count": {"$sum": 1},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "contacts_count": "$_id",
                    "supplier_count": 1,
                }
            },
            {"$sort": {"contacts_count": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_suppliers_by_identity(
        self,
        ruc: str | None = None,
        commercial_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista suppliers proyectando identidad, ubicacion y contactos vinculados."""

        match: dict[str, Any] = {}
        if ruc and ruc.strip():
            match["ruc"] = ruc.strip()
        if commercial_name and commercial_name.strip():
            match["commercial_name"] = {"$regex": commercial_name.strip(), "$options": "i"}

        pipeline = [
            {"$match": match},
            {
                "$lookup": {
                    "from": "ubigeo",
                    "localField": "ubigeo_code",
                    "foreignField": "code",
                    "as": "ubigeo_info",
                }
            },
            {
                "$unwind": {
                    "path": "$ubigeo_info",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {
                "$project": {
                    "_id": {"$toString": "$_id"},
                    "commercial_name": 1,
                    "ruc": 1,
                    "phone": 1,
                    "email": 1,
                    "address": 1,
                    "ubigeo_code": 1,
                    "location": {
                        "$cond": {
                            "if": {"$ifNull": ["$location", False]},
                            "then": "$location",
                            "else": {
                                "region": "$ubigeo_info.region",
                                "province": "$ubigeo_info.province",
                                "district": "$ubigeo_info.district",
                            },
                        }
                    },
                    "contacts": {
                        "$cond": {
                            "if": {"$isArray": "$contacts"},
                            "then": "$contacts",
                            "else": [
                                {"type": "phone", "value": "$phone"},
                                {"type": "email", "value": "$email"},
                            ],
                        }
                    },
                }
            },
            {"$sort": {"commercial_name": 1, "ruc": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)
