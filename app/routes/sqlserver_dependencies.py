"""Shared SQL Server route helpers."""

from collections.abc import Awaitable
from typing import TypeVar

from fastapi import HTTPException, status

from app.database.sqlserver import SqlServerConnectionError

T = TypeVar("T")


async def run_sqlserver_request(request: Awaitable[T]) -> T:
    """Converts SQL Server connection failures into an HTTP service error.

    Args:
        request: Awaitable service call targeting SQL Server.

    Returns:
        T: Result produced by the awaited SQL Server service call.

    Raises:
        HTTPException: If SQL Server cannot be reached or is misconfigured.
    """
    try:
        return await request
    except SqlServerConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
