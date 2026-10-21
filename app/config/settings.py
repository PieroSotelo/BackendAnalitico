"""Configuracion centralizada de la aplicacion."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variables de entorno utilizadas por el modulo de suppliers."""

    mongo_uri: str = ""
    database_name: str = "losqueensagro_db"
    suppliers_collection: str = "supplier"
    products_collection: str = "product"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve una unica instancia cacheada de la configuracion."""

    return Settings()
