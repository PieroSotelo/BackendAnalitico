"""Conexion configurable a SQL Server para consultas analiticas."""

from collections.abc import Generator

import pyodbc

from app.config.settings import get_settings


def get_sql_connection() -> Generator[pyodbc.Connection, None, None]:
    """Entrega una conexion por request y la cierra al finalizar."""

    connection_string = get_settings().sql_server_connection_string
    if not connection_string:
        raise RuntimeError("SQL_SERVER_CONNECTION_STRING no esta configurado.")
    connection = pyodbc.connect(connection_string)
    try:
        yield connection
    finally:
        connection.close()
