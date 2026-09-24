"""Cliente y dependencias de acceso asincrono a MongoDB."""

import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config.settings import get_settings


settings = get_settings()
client = AsyncIOMotorClient(settings.mongo_uri, tlsCAFile=certifi.where())
database = client[settings.database_name]


def get_database() -> AsyncIOMotorDatabase:
    """Expone la base de datos para las dependencias de FastAPI."""

    return database


async def close_mongodb() -> None:
    """Cierra el cliente al apagar la aplicacion."""

    client.close()
