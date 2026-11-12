"""Centralized application configuration settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment variables and application settings."""

    mongo_uri: str = ""
    database_name: str = "losqueensagro_db"
    suppliers_collection: str = "supplier"
    products_collection: str = "product"
    sqlserver_host: str = "localhost"
    sqlserver_port: int = 1433
    sqlserver_database: str = "losqueens_db"
    sqlserver_username: str = ""
    sqlserver_password: str = ""
    sqlserver_driver: str = "ODBC Driver 18 for SQL Server"
    sqlserver_encrypt: bool = False
    sqlserver_trust_server_certificate: bool = True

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
