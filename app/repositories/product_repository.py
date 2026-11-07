"""Data access repository for the product collection."""

from typing import Any

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

DEFAULT_COLLECTION = "product"
CATEGORY_COLLECTION = "category"
SUPPLIER_COLLECTION = "supplier"


class ProductRepository:
    """Provides pure data access operations for products without business logic."""

    def __init__(
        self,
        database: AsyncIOMotorDatabase,
        collection_name: str = DEFAULT_COLLECTION,
    ) -> None:
        """Initializes the repository with the database and collections.

        Args:
            database: Asynchronous MongoDB database instance.
            collection_name: Name of the product collection.
        """
        self.collection = database[collection_name]
        self.category_collection = database[CATEGORY_COLLECTION]
        self.supplier_collection = database[SUPPLIER_COLLECTION]

    async def get_all_products(self) -> list[dict[str, Any]]:
        """Retrieves all product documents from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of product documents.
        """
        cursor = self.collection.find()
        return await cursor.to_list(length=None)

    async def get_all_categories(self) -> list[dict[str, Any]]:
        """Retrieves all category documents from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of category documents.
        """
        cursor = self.category_collection.find()
        return await cursor.to_list(length=None)

    async def get_all_suppliers(self) -> list[dict[str, Any]]:
        """Retrieves all supplier documents from the collection.

        Returns:
            list[dict[str, Any]]: Raw list of supplier documents.
        """
        cursor = self.supplier_collection.find()
        return await cursor.to_list(length=None)

    async def get_product_by_id(self, product_id: str) -> dict[str, Any] | None:
        """Finds a product record by its identifier.

        Args:
            product_id: Hexadecimal ObjectId string or textual code.

        Returns:
            dict[str, Any] | None: Product document if found, None otherwise.
        """
        filters: list[dict[str, Any]] = [
            {"product_id": product_id},
            {"code": product_id},
        ]
        if ObjectId.is_valid(product_id):
            filters.insert(0, {"_id": ObjectId(product_id)})
        return await self.collection.find_one({"$or": filters})
