"""Shared supplier route dependencies."""

from typing import Annotated

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config.settings import get_settings
from app.database.mongodb import get_database
from app.repositories.supplier_repository import SupplierRepository
from app.services.analytics.supplier_service import SupplierAnalyticsService


def get_supplier_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> SupplierAnalyticsService:
    """Builds the supplier analytics service using the database dependency.

    Args:
        database: Active MongoDB database connection.

    Returns:
        SupplierAnalyticsService: Configured supplier analytics service instance.
    """
    settings = get_settings()
    repository = SupplierRepository(database, settings.suppliers_collection)
    return SupplierAnalyticsService(repository)
