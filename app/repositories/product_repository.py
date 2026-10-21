"""Consultas de agregacion para el documento maestro product."""

from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase


def _lookup_stages() -> list[dict[str, Any]]:
    """Resuelve category_id y supplier_id hacia category y supplier.

    Compara ambos lados como texto, asi funciona con ObjectId y con string.
    Si no hay coincidencia, usa el objeto embebido (si existe) o un valor por defecto.
    """

    return [
        {
            "$lookup": {
                "from": "category",
                "let": {"ref": "$category_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$or": [
                                    {
                                        "$eq": [
                                            {"$toString": "$_id"},
                                            {"$toString": "$$ref"},
                                        ]
                                    },
                                    {
                                        "$eq": [
                                            {"$toString": "$id"},
                                            {"$toString": "$$ref"},
                                        ]
                                    },
                                ]
                            }
                        }
                    },
                    {"$project": {"_id": 0, "name": 1, "description": 1}},
                ],
                "as": "_category",
            }
        },
        {
            "$lookup": {
                "from": "supplier",
                "let": {"ref": "$supplier_id"},
                "pipeline": [
                    {"$match": {"$expr": {"$eq": [{"$toString": "$_id"}, {"$toString": "$$ref"}]}}},
                    {"$project": {"_id": 0, "commercial_name": 1, "ruc": 1}},
                ],
                "as": "_supplier",
            }
        },
        {
            "$set": {
                "category": {
                    "$ifNull": [
                        {"$first": "$_category"},
                        "$category",
                        {"name": "Sin categoria", "description": ""},
                    ]
                },
                "supplier": {
                    "$ifNull": [
                        {"$first": "$_supplier"},
                        "$supplier",
                        {"commercial_name": "Sin proveedor", "ruc": ""},
                    ]
                },
            }
        },
        {"$unset": ["_category", "_supplier"]},
    ]


class ProductRepository:
    """Ejecuta consultas analiticas sobre la coleccion product."""

    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str = "product") -> None:
        self.collection = database[collection_name]

    async def get_product_by_id(self, product_id: str) -> dict[str, Any] | None:
        """Busca el producto del catalogo por ObjectId o identificador textual."""

        filters: list[dict[str, Any]] = [{"product_id": product_id}, {"code": product_id}]
        if ObjectId.is_valid(product_id):
            filters.insert(0, {"_id": ObjectId(product_id)})
        return await self.collection.find_one(
            {"$or": filters},
            {"_id": 0, "name": 1, "category": 1, "unit_price": 1},
        )

    async def get_category_summary(self) -> list[dict[str, Any]]:
        """Agrupa agroquimicos por category.name y calcula precio promedio."""

        pipeline = [
            *_lookup_stages(),
            {
                "$group": {
                    "_id": {"$ifNull": ["$category.name", "Sin categoria"]},
                    "product_count": {"$sum": 1},
                    "average_unit_price": {"$avg": {"$convert": {"input": "$unit_price", "to": "double", "onError": 0, "onNull": 0}}},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "category_name": "$_id",
                    "product_count": 1,
                    "average_unit_price": {"$round": ["$average_unit_price", 2]},
                }
            },
            {"$sort": {"product_count": -1, "category_name": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_products_expiring_soon(self, days_ahead: int) -> list[dict[str, Any]]:
        """Lista productos con vencimiento entre ahora y el limite indicado."""

        now = datetime.now(timezone.utc)
        deadline = now + timedelta(days=days_ahead)
        pipeline = [
            {
                "$set": {
                    "_expiration_date": {
                        "$convert": {
                            "input": {
                                "$cond": [
                                    {"$eq": [{"$type": "$expiration_date"}, "object"]},
                                    {
                                        "$let": {
                                            "vars": {
                                                "date_entry": {
                                                    "$arrayElemAt": [
                                                        {
                                                            "$filter": {
                                                                "input": {"$objectToArray": "$expiration_date"},
                                                                "as": "entry",
                                                                "cond": {"$eq": ["$$entry.k", {"$literal": "$date"}]},
                                                            }
                                                        },
                                                        0,
                                                    ]
                                                }
                                            },
                                            "in": "$$date_entry.v",
                                        }
                                    },
                                    "$expiration_date",
                                ]
                            },
                            "to": "date",
                            "onError": None,
                            "onNull": None,
                        }
                    }
                }
            },
            {"$match": {"_expiration_date": {"$gte": now, "$lte": deadline}}},
            *_lookup_stages(),
            {
                "$project": {
                    "_id": {"$toString": "$_id"},
                    "name": 1,
                    "description": 1,
                    "media_unit": 1,
                    "unit_price": {"$convert": {"input": "$unit_price", "to": "double", "onError": 0, "onNull": 0}},
                    "quantity": {"$convert": {"input": "$quantity", "to": "int", "onError": 0, "onNull": 0}},
                    "expiration_date": "$_expiration_date",
                    "state": {"$ifNull": ["$state", "A"]},
                    "created_date": 1,
                    "updated_date": 1,
                    "category": 1,
                    "supplier": 1,
                }
            },
            {"$sort": {"expiration_date": 1, "name": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_supplier_summary(self) -> list[dict[str, Any]]:
        """Agrupa agroquimicos por supplier.commercial_name."""

        pipeline = [
            *_lookup_stages(),
            {
                "$group": {
                    "_id": {
                        "commercial_name": {"$ifNull": ["$supplier.commercial_name", "Sin proveedor"]},
                        "ruc": {"$ifNull": ["$supplier.ruc", "Sin RUC"]},
                    },
                    "product_count": {"$sum": 1},
                    "average_unit_price": {"$avg": {"$convert": {"input": "$unit_price", "to": "double", "onError": 0, "onNull": 0}}},
                    "products": {"$push": "$name"},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "supplier_commercial_name": "$_id.commercial_name",
                    "supplier_ruc": "$_id.ruc",
                    "product_count": 1,
                    "average_unit_price": {"$round": ["$average_unit_price", 2]},
                    "products": 1,
                }
            },
            {"$sort": {"product_count": -1, "supplier_commercial_name": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_price_range_summary(self) -> list[dict[str, Any]]:
        pipeline = [
            {
                "$set": {
                    "_price": {
                        "$convert": {
                            "input": "$unit_price",
                            "to": "double",
                            "onError": 0,
                            "onNull": 0,
                        }
                    }
                }
            },
            {
                "$project": {
                    "price_range": {
                        "$switch": {
                            "branches": [
                                {"case": {"$lt": ["$_price", 50]}, "then": "0-49.99"},
                                {"case": {"$lt": ["$_price", 100]}, "then": "50-99.99"},
                                {"case": {"$lt": ["$_price", 500]}, "then": "100-499.99"},
                            ],
                            "default": "500 a mas",
                        }
                    }
                }
            },
            {"$group": {"_id": "$price_range", "product_count": {"$sum": 1}}},
            {"$project": {"_id": 0, "price_range": "$_id", "product_count": 1}},
            {"$sort": {"price_range": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_inventory_summary(self) -> list[dict[str, Any]]:
        pipeline = [
            {
                "$set": {
                    "_quantity": {
                        "$convert": {
                            "input": "$quantity",
                            "to": "int",
                            "onError": 0,
                            "onNull": 0,
                        }
                    },
                    "_state": {"$ifNull": ["$state", "A"]},
                }
            },
            {
                "$group": {
                    "_id": "$_state",
                    "product_count": {"$sum": 1},
                    "total_quantity": {"$sum": "$_quantity"},
                    "average_quantity": {"$avg": "$_quantity"},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "state": "$_id",
                    "product_count": 1,
                    "total_quantity": 1,
                    "average_quantity": {"$round": ["$average_quantity", 2]},
                }
            },
            {"$sort": {"state": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)

    async def get_expiration_summary(self) -> list[dict[str, Any]]:
        pipeline = [
            {
                "$set": {
                    "_expiration": {
                        "$convert": {
                            "input": {
                                "$cond": [
                                    {"$eq": [{"$type": "$expiration_date"}, "object"]},
                                    {
                                        "$let": {
                                            "vars": {
                                                "date_entry": {
                                                    "$arrayElemAt": [
                                                        {
                                                            "$filter": {
                                                                "input": {"$objectToArray": "$expiration_date"},
                                                                "as": "entry",
                                                                "cond": {"$eq": ["$$entry.k", {"$literal": "$date"}]},
                                                            }
                                                        },
                                                        0,
                                                    ]
                                                }
                                            },
                                            "in": "$$date_entry.v",
                                        }
                                    },
                                    "$expiration_date",
                                ]
                            },
                            "to": "date",
                            "onError": None,
                            "onNull": None,
                        }
                    }
                }
            },
            {
                "$project": {
                    "status": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$eq": ["$_expiration", None]},
                                    "then": "sin_fecha",
                                },
                                {
                                    "case": {"$lt": ["$_expiration", "$$NOW"]},
                                    "then": "vencido",
                                },
                            ],
                            "default": "vigente",
                        }
                    }
                }
            },
            {"$group": {"_id": "$status", "product_count": {"$sum": 1}}},
            {"$project": {"_id": 0, "status": "$_id", "product_count": 1}},
            {"$sort": {"status": 1}},
        ]
        return await self.collection.aggregate(pipeline).to_list(length=None)