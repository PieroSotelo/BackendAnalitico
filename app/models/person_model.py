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
    geographic_code: str | None = Field(default=None, alias="ubigeo_code")
    role: str


class PersonRoleSummary(BaseModel):
    """Aggregated count of persons grouped by role."""

    role: str
    person_count: int = Field(ge=0)


class PersonLocationSummary(BaseModel):
    """Aggregated count of persons grouped by district."""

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


class PersonRegistrationMonth(BaseModel):
    """Monthly count of persons created in a calendar month."""

    year: int = Field(ge=1)
    month: int = Field(ge=1, le=12)
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    person_count: int = Field(ge=0)


class PersonRegistrationTrend(BaseModel):
    """Monthly registration counts and records excluded for invalid dates."""

    months: list[PersonRegistrationMonth]
    excluded_without_created_date: int = Field(ge=0)
