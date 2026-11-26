"""Shared person route dependencies."""

from typing import Annotated

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.repositories.person_repository import PersonRepository
from app.services.analytics.person_service import PersonAnalyticsService


def get_person_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> PersonAnalyticsService:
    """Builds the person analytics service using the database dependency.

    Args:
        database: Active MongoDB database connection.

    Returns:
        PersonAnalyticsService: Configured person analytics service instance.
    """
    return PersonAnalyticsService(PersonRepository(database))
