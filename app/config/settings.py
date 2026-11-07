"""Centralized application configuration settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment variables and application settings."""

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
    """Retrieves a cached singleton instance of the application settings.

    Returns:
        Settings: The application settings instance.
    """
    return Settings()
