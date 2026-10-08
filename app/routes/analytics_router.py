"""Endpoint para indicadores que integran fuentes heterogeneas."""

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
import pyodbc

from app.database.mongodb import get_database
from app.database.sqlserver import get_sql_connection
from app.models.analytics_model import IndicatorResponse
from app.repositories.product_repository import ProductRepository
from app.repositories.sales_repository import SalesRepository
from app.services.analytics_service import AnalyticsService


router = APIRouter(prefix="/analytics", tags=["Analytics"])


def get_analytics_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
    connection: Annotated[pyodbc.Connection, Depends(get_sql_connection)],
) -> AnalyticsService:
    """Construye el servicio con los repositorios de ambas fuentes."""

    return AnalyticsService(SalesRepository(connection), ProductRepository(database))


@router.get(
    "/top-product",
    response_model=IndicatorResponse | None,
    summary="Producto mas vendido del mes",
    description=(
        "Agrega las ventas de SQL Server por producto y obtiene el nombre "
        "y precio del catalogo de MongoDB."
    ),
)
async def get_top_product(
    month: Annotated[
        str | None,
        Query(
            description="Mes a consultar, formato YYYY-MM.",
            pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
            examples=["2026-10"],
        ),
    ] = None,
    service: AnalyticsService = Depends(get_analytics_service),
) -> IndicatorResponse | None:
    """Retorna el producto con mayor cantidad vendida en el mes."""

    if month is None:
        selected_month = date.today().replace(day=1)
    else:
        try:
            selected_month = datetime.strptime(month, "%Y-%m").date()
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="El parametro month debe tener el formato YYYY-MM.",
            ) from error

    if selected_month.year < 2000 or selected_month.year > 2100:
        raise HTTPException(
            status_code=422, detail="El año debe estar entre 2000 y 2100."
        )
    try:
        return await service.get_top_product(selected_month)
    except LookupError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except (RuntimeError, pyodbc.Error) as error:
        raise HTTPException(
            status_code=503,
            detail="No fue posible consultar las fuentes de datos.",
        ) from error
