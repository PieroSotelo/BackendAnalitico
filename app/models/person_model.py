"""Pydantic models for the person master entity."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PersonResponse(BaseModel):
    """Public representation of a person record."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="MongoDB identifier converted to string")
    name: str
    last_name: str
    document: Any | None = None
    phone: str | None = None
    email: str | None = None
    street: str | None = None
    ubigeo_code: str | None = None
    role: str


class PersonRoleSummary(BaseModel):
    """Aggregated count of persons grouped by role."""

    role: str
    person_count: int = Field(ge=0)


class PersonLocationSummary(BaseModel):
    """Aggregated count of persons grouped by region or province."""

    location: str
    person_count: int = Field(ge=0)


class PersonContactSummary(BaseModel):
    """Aggregated count of persons by contact channel availability."""

    contact_status: str
    person_count: int = Field(ge=0)


class PersonRoleLocationSummary(BaseModel):
    """Aggregated count of persons grouped by role and location."""

    role: str
    location: str
    person_count: int = Field(ge=0)


class PersonDocumentSummary(BaseModel):
    """Aggregated count of persons by identity document status."""

    document_status: str
    person_count: int = Field(ge=0)
