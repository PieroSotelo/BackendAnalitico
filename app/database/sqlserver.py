"""SQL Server connection helpers."""

from contextlib import closing
from typing import Any

from app.config.constants import SQLSERVER_CONNECTION_TIMEOUT_SECONDS
from app.config.settings import get_settings


class SqlServerConnectionError(RuntimeError):
    """Raised when SQL Server is not configured or cannot be reached."""


def _build_auth_options(settings: Any) -> list[str]:
    """Builds SQL Server authentication options for the connection string."""
    if settings.sqlserver_username:
        return [
            f"UID={settings.sqlserver_username}",
            f"PWD={settings.sqlserver_password}",
        ]
    return ["Trusted_Connection=yes"]


def build_connection_string(settings: Any | None = None) -> str:
    """Builds a SQL Server connection string for local or RDS deployments.

    Args:
        settings: Optional settings object overriding the cached configuration.

    Returns:
        str: Formatted ODBC connection string.
    """
    current_settings = settings or get_settings()
    server = f"{current_settings.sqlserver_host},{current_settings.sqlserver_port}"
    trust_cert = "yes" if current_settings.sqlserver_trust_server_certificate else "no"
    options = [
        f"DRIVER={{{current_settings.sqlserver_driver}}}",
        f"SERVER={server}",
        f"DATABASE={current_settings.sqlserver_database}",
        f"Encrypt={'yes' if current_settings.sqlserver_encrypt else 'no'}",
        f"TrustServerCertificate={trust_cert}",
        *_build_auth_options(current_settings),
    ]
    return ";".join(options)


def get_sql_connection():
    """Opens a SQL Server connection using the configured environment.

    Returns:
        pyodbc.Connection: Active SQL Server database connection.

    Raises:
        SqlServerConnectionError: If pyodbc is missing or the connection fails.
    """
    try:
        import pyodbc
    except ImportError as exc:
        raise SqlServerConnectionError(
            "pyodbc o sus dependencias nativas no están instalados. "
            "Instale pyodbc, unixODBC y el controlador ODBC de SQL Server."
        ) from exc
    try:
        return pyodbc.connect(
            build_connection_string(),
            timeout=SQLSERVER_CONNECTION_TIMEOUT_SECONDS,
        )
    except pyodbc.Error as exc:
        raise SqlServerConnectionError(
            "No se pudo conectar a SQL Server. Revise SQLSERVER_HOST, "
            "credenciales y el controlador ODBC instalado."
        ) from exc


def close_sql_connection(connection: Any) -> None:
    """Closes a SQL Server connection if one was created.

    Args:
        connection: Active pyodbc connection instance or None.
    """
    if connection is not None:
        with closing(connection):
            pass


def fetch_sql_rows(query: str, params: list[Any] | None = None) -> list[Any]:
    """Executes a SQL Server query and closes its connection.

    Args:
        query: Parameterized SQL query to execute.
        params: Optional values bound to the query placeholders.

    Returns:
        list[Any]: Raw rows returned by SQL Server.
    """
    connection = None
    try:
        connection = get_sql_connection()
        cursor = connection.cursor()
        if params is None:
            cursor.execute(query)
        else:
            cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        close_sql_connection(connection)
