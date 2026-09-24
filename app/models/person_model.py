"""Modelos Pydantic para el documento maestro person."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PersonResponse(BaseModel):
    """Representacion publica del documento person."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str = Field(alias="_id", description="Identificador MongoDB convertido a string")
    name: str
    last_name: str
    document: Any | None = None
    contacts: list[Any] = Field(default_factory=list)
    addresses: list[Any] = Field(default_factory=list)
    role: str


class PersonRoleSummary(BaseModel):
    """Cantidad de personas agrupadas por rol."""

    role: str
    person_count: int = Field(ge=0)


class PersonLocationSummary(BaseModel):
    """Cantidad de personas agrupadas por region o provincia."""

    location: str
    person_count: int = Field(ge=0)
