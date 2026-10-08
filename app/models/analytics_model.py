"""Contratos de respuesta para indicadores analiticos."""

from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class TopProductData(BaseModel):
    """Datos combinados de SQL Server y MongoDB."""

    product_id: str
    product: str
    category: Any = None
    quantity: float = Field(ge=0)


class IndicatorResponse(BaseModel):
    """Contrato estandar de indicadores para consumidores frontend."""

    indicator: str
    title: str
    chart_type: str
    data: TopProductData
    sources: list[str]
    month: date
