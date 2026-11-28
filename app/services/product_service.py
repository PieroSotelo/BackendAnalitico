"""Product service facade and dependency factory."""

from typing import Annotated

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.repositories.product_repository import ProductRepository
from app.services.analytics.product_service import (
    ProductAnalyticsService,
    ProductAnalyticsService as ProductService,
)

__all__ = ["ProductService", "get_product_service"]


def get_product_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> ProductAnalyticsService:
    """Builds the product analytics service using the database dependency.

    Args:
        database: Active MongoDB database connection.

    Returns:
        ProductAnalyticsService: Configured product analytics service instance.
    """
    repository = ProductRepository(database)
    return ProductAnalyticsService(repository)
