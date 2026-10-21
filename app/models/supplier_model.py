"""Modelos Pydantic para el documento maestro supplier."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UbigeoResponse(BaseModel):
    """Ubicacion geografica del proveedor."""

    model_config = ConfigDict(from_attributes=True)

    region: str | None = None
    province: str | None = None
    district: str | None = None


class SupplierResponse(BaseModel):
    """Representacion del documento supplier en las respuestas de API."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="Identificador MongoDB convertido a string")
    commercial_name: str
    ruc: str
    location: UbigeoResponse | None = None
    contacts: list[Any] = Field(default_factory=list)
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    ubigeo_code: str | None = None


class SupplierRegionSummary(BaseModel):
    """Cantidad de proveedores agrupados por region."""

    region: str
    supplier_count: int = Field(ge=0)


class SupplierContactsSummary(BaseModel):
    """Cantidad de proveedores segun sus contactos registrados."""

    contacts_count: int = Field(ge=0)
    supplier_count: int = Field(ge=0)


class SupplierContactCoverageSummary(BaseModel):
    contact_status: str
    supplier_count: int = Field(ge=0)


class SupplierProvinceSummary(BaseModel):
    province: str
    supplier_count: int = Field(ge=0)


class SupplierCompletenessSummary(BaseModel):
    profile_status: str
    supplier_count: int = Field(ge=0)
