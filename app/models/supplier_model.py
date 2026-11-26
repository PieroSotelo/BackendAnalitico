"""Pydantic models for the supplier master entity."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class GeographicLocationResponse(BaseModel):
    """Geographic location information for a supplier."""

    model_config = ConfigDict(from_attributes=True)

    region: str | None = None
    province: str | None = None
    district: str | None = None


class SupplierResponse(BaseModel):
    """Public representation of a supplier document."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="MongoDB identifier converted to string")
    commercial_name: str
    ruc: str
    location: GeographicLocationResponse | None = None
    contacts: list[Any] = Field(default_factory=list)
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    geographic_code: str | None = Field(default=None, alias="ubigeo_code")


class SupplierRegionSummary(BaseModel):
    """Summary of supplier count grouped by geographical region."""

    region: str
    supplier_count: int = Field(ge=0)


class SupplierContactsSummary(BaseModel):
    """Summary of suppliers grouped by number of registered contacts."""

    contacts_count: int = Field(ge=0)
    supplier_count: int = Field(ge=0)


class SupplierContactCoverageSummary(BaseModel):
    """Summary of suppliers grouped by contact channel status."""

    contact_status: str
    supplier_count: int = Field(ge=0)


class SupplierProvinceSummary(BaseModel):
    """Summary of suppliers grouped by province."""

    province: str
    supplier_count: int = Field(ge=0)


class SupplierCompletenessSummary(BaseModel):
    """Summary of suppliers grouped by profile completeness status."""

    profile_status: str
    supplier_count: int = Field(ge=0)
