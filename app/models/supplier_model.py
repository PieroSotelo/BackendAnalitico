"""Modelos Pydantic para el documento maestro supplier."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UbigeoResponse(BaseModel):
    """Ubicacion geografica del proveedor."""

    model_config = ConfigDict(from_attributes=True)

    region: str
    province: str
    district: str


class SupplierResponse(BaseModel):
    """Representacion del documento supplier en las respuestas de API."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="Identificador MongoDB convertido a string")
    commercial_name: str
    ruc: str
    location: UbigeoResponse
    contacts: list[Any] = Field(default_factory=list)


class SupplierRegionSummary(BaseModel):
    """Cantidad de proveedores agrupados por region."""

    region: str
    supplier_count: int = Field(ge=0)


class SupplierContactsSummary(BaseModel):
    """Cantidad de proveedores segun sus contactos registrados."""

    contacts_count: int = Field(ge=0)
    supplier_count: int = Field(ge=0)
