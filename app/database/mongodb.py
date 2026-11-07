"""Client and dependencies for asynchronous MongoDB access."""

import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config.settings import get_settings


class DatabaseConnectionError(RuntimeError):
    """Raised when the database connection is not configured or unavailable."""


SETTINGS = get_settings()
settings = SETTINGS


def _is_tls_enabled(uri: str) -> bool:
    """Determines whether TLS should be enabled for the connection string.

    Args:
        uri: The MongoDB connection URI.

    Returns:
        bool: True if TLS is required, False otherwise.
    """
    normalized_uri = uri.lower()
    return (
        normalized_uri.startswith("mongodb+srv://")
        or "tls=true" in normalized_uri
        or "ssl=true" in normalized_uri
    )


def _create_client(uri: str) -> AsyncIOMotorClient:
    """Creates an asynchronous Motor client configured for the URI.

    Args:
        uri: The MongoDB connection URI.

    Returns:
        AsyncIOMotorClient: Initialized Motor client instance.
    """
    if _is_tls_enabled(uri):
        return AsyncIOMotorClient(uri, tlsCAFile=certifi.where())
    return AsyncIOMotorClient(uri)


client = _create_client(SETTINGS.mongo_uri) if SETTINGS.mongo_uri else None
database = client[SETTINGS.database_name] if client else None


def get_database() -> AsyncIOMotorDatabase:
    """Exposes the MongoDB database instance for FastAPI dependencies.

    Returns:
        AsyncIOMotorDatabase: The active database connection.

    Raises:
        DatabaseConnectionError: If the database client is not configured.
    """
    if database is None:
        raise DatabaseConnectionError("MONGO_URI is not configured.")
    return database


async def close_mongodb() -> None:
    """Closes the MongoDB client when the application shuts down."""
    if client is not None:
        client.close()
