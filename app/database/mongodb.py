"""Cliente y dependencias de acceso asincrono a MongoDB."""

import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config.settings import get_settings


settings = get_settings()
client = AsyncIOMotorClient(settings.mongo_uri, tlsCAFile=certifi.where()) if settings.mongo_uri else None
database = client[settings.database_name] if client else None


def get_database() -> AsyncIOMotorDatabase:
    """Expone la base de datos para las dependencias de FastAPI."""

    if database is None:
        raise RuntimeError("MONGO_URI no esta configurado.")
    return database


async def close_mongodb() -> None:
    """Cierra el cliente al apagar la aplicacion."""

    if client is not None:
        client.close()
