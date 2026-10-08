"""Configuracion centralizada de la aplicacion."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variables de entorno utilizadas por el modulo de suppliers."""

    mongo_uri: str = ""
    database_name: str = "losqueensagro_db"
    suppliers_collection: str = "suppliers"
    products_collection: str = "product"
    sql_server_connection_string: str = ""
    sql_sales_order_table: str = "sale_order"
    sql_sales_detail_table: str = "order_details"
    sql_sales_product_column: str = "product_id"
    sql_sales_quantity_column: str = "quantity"
    sql_sales_date_column: str = "sale_order_date"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve una unica instancia cacheada de la configuracion."""

    return Settings()
