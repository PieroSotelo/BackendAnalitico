"""Consultas de agregacion para el documento maestro supplier."""

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase


class SupplierRepository:
    """Ejecuta consultas analiticas sin contener reglas de presentacion."""

    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str = "suppliers") -> None:
        self.collection = database[collection_name]

    async def get_supplier_distribution_by_region(self) -> list[dict[str, Any]]:
        """Cuenta proveedores agrupandolos por location.region."""

        pipeline = [
            {
                "$project": {
                    "region": {"$ifNull": ["$location.region", "Sin region"]},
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
        """Cuenta proveedores segun la cantidad de elementos de contacts."""

        pipeline = [
            {
                "$project": {
                    "contacts_count": {
                        "$size": {"$ifNull": ["$contacts", []]},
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
        """Lista suppliers proyectando solo identidad, ubicacion y contactos."""

        match: dict[str, Any] = {}
        if ruc:
            match["ruc"] = ruc
        if commercial_name:
            match["commercial_name"] = {"$regex": commercial_name, "$options": "i"}

        pipeline = [
            {"$match": match},
            {
                "$project": {
                    "_id": {"$toString": "$_id"},
                    "commercial_name": 1,
                    "ruc": 1,
                    "location": 1,
                    "contacts": {"$ifNull": ["$contacts", []]},
                }
            },
            {"$sort": {"commercial_name": 1, "ruc": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)
