"""Endpoints HTTP para el documento maestro person."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.models.person_model import (
    PersonLocationSummary,
    PersonResponse,
    PersonRoleSummary,
)
from app.repositories.person_repository import PersonRepository
from app.services.person_service import PersonService


router = APIRouter(prefix="/persons/analytics", tags=["Persons"])


def get_person_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> PersonService:
    """Construye el servicio usando la coleccion person."""

    return PersonService(PersonRepository(database, "person"))


@router.get(
    "/role-summary",
    response_model=list[PersonRoleSummary],
    summary="Resumen de personas por rol",
    description="Cuenta personas agrupadas por role.",
)
async def get_role_summary(
    service: PersonService = Depends(get_person_service),
) -> list[PersonRoleSummary]:
    """Consulta la distribucion de personas por rol."""

    return await service.get_role_summary()


@router.get(
    "/location-summary",
    response_model=list[PersonLocationSummary],
    summary="Resumen de personas por ubicacion",
    description="Cuenta personas agrupadas por addresses.region o addresses.province.",
)
async def get_location_summary(
    service: PersonService = Depends(get_person_service),
) -> list[PersonLocationSummary]:
    """Consulta la distribucion de personas por ubicacion."""

    return await service.get_location_summary()


@router.get(
    "/persons",
    response_model=list[PersonResponse],
    summary="Listado de personas",
    description="Lista personas sin exponer el campo password.",
)
async def get_persons(
    document: Annotated[str | None, Query(description="Filtrar por documento exacto")] = None,
    name: Annotated[str | None, Query(description="Buscar por nombre o apellido")] = None,
    role: Annotated[str | None, Query(description="Filtrar por rol")] = None,
    service: PersonService = Depends(get_person_service),
) -> list[PersonResponse]:
    """Consulta personas filtradas opcionalmente por identidad o rol."""

    return await service.get_persons(document, name, role)
