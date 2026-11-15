"""HTTP endpoints for person analytics."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.models.person_model import (
    PersonContactSummary,
    PersonDocumentSummary,
    PersonLocationSummary,
    PersonRegistrationTrend,
    PersonResponse,
    PersonRoleLocationSummary,
    PersonRoleSummary,
)
from app.repositories.person_repository import PersonRepository
from app.services.analytics.person_service import PersonAnalyticsService

router = APIRouter(prefix="/persons/analytics", tags=["Persons"])


def get_person_service(
    database: Annotated[AsyncIOMotorDatabase, Depends(get_database)],
) -> PersonAnalyticsService:
    """Builds the person analytics service using the database dependency.

    Args:
        database: Active MongoDB database connection.

    Returns:
        PersonAnalyticsService: Configured person analytics service instance.
    """
    repository = PersonRepository(database)
    return PersonAnalyticsService(repository)


@router.get(
    "/registration-trend",
    response_model=PersonRegistrationTrend,
    summary="Altas mensuales de personas",
    description=(
        "Cuenta personas por mes calendario de created_date en la zona "
        "America/Lima, incluyendo activas e inactivas. created_date se almacena "
        "como BSON Date; los datetime sin zona devueltos por MongoDB se "
        "interpretan como UTC. Los registros sin fecha, nulos o cuyo tipo no "
        "sea BSON Date se excluyen y se informan en "
        "excluded_without_created_date."
    ),
)
async def get_registration_trend(
    months: Annotated[
        int,
        Query(
            ge=1,
            le=60,
            description="Cantidad de meses calendario, incluyendo el mes actual",
        ),
    ] = 12,
    service: PersonAnalyticsService = Depends(get_person_service),
) -> PersonRegistrationTrend:
    """Retrieves monthly person registrations and the count excluded for dates."""
    return await service.get_registration_trend(months)


@router.get(
    "/role-summary",
    response_model=list[PersonRoleSummary],
    summary="Resumen de personas por rol",
    description="Cuenta personas agrupadas por role.",
)
async def get_role_summary(
    service: PersonAnalyticsService = Depends(get_person_service),
) -> list[PersonRoleSummary]:
    """Retrieves distribution of persons by role.

    Args:
        service: Injected person analytics service.

    Returns:
        list[PersonRoleSummary]: List of role summary indicators.
    """
    return await service.get_role_summary()


@router.get(
    "/location-summary",
    response_model=list[PersonLocationSummary],
    summary="Resumen de personas por distrito",
    description=(
        "Cuenta personas agrupadas por distrito de la colección ubigeo, "
        "relacionada mediante el código Ubigeo de cada persona. Las personas "
        "sin correspondencia o sin distrito se agrupan como 'Sin distrito'."
    ),
)
async def get_location_summary(
    service: PersonAnalyticsService = Depends(get_person_service),
) -> list[PersonLocationSummary]:
    """Retrieves distribution of persons by geographic location.

    Args:
        service: Injected person analytics service.

    Returns:
        list[PersonLocationSummary]: List of location summary indicators.
    """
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
    service: PersonAnalyticsService = Depends(get_person_service),
) -> list[PersonResponse]:
    """Retrieves persons matching optional identity or role filters.

    Args:
        document: Optional document number.
        name: Optional name substring.
        role: Optional role name.
        service: Injected person analytics service.

    Returns:
        list[PersonResponse]: List of matching person records.
    """
    return await service.get_persons(document, name, role)


@router.get(
    "/contact-summary",
    response_model=list[PersonContactSummary],
    summary="Resumen de contacto de personas",
    description="Resume la disponibilidad de telefono y correo.",
)
async def get_contact_summary(
    service: PersonAnalyticsService = Depends(get_person_service),
) -> list[PersonContactSummary]:
    """Retrieves summary of person contact channel availability.

    Args:
        service: Injected person analytics service.

    Returns:
        list[PersonContactSummary]: Contact availability breakdown.
    """
    return await service.get_contact_summary()


@router.get(
    "/role-location-summary",
    response_model=list[PersonRoleLocationSummary],
    summary="Resumen de personas por rol y region",
    description=(
        "Agrupa personas por rol y región. Admite filtros opcionales por rol "
        "y por nombre de región, que pueden combinarse."
    ),
)
async def get_role_location_summary(
    role: Annotated[
        Literal["ADM", "VEN", "ALM", "CLI"] | None,
        Query(
            description="Filtrar por código de rol: ADM, VEN, ALM o CLI",
        ),
    ] = None,
    region: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=50,
            pattern=r".*\S.*",
            description="Filtrar por nombre de región (hasta 50 caracteres)",
        ),
    ] = None,
    service: PersonAnalyticsService = Depends(get_person_service),
) -> list[PersonRoleLocationSummary]:
    """Retrieves the role and region distribution with optional filters.

    Args:
        role: Optional exact role.
        region: Optional region name, matched without case sensitivity.
        service: Injected person analytics service.

    Returns:
        list[PersonRoleLocationSummary]: Role and location distribution.
    """
    return await service.get_role_location_summary(role, region)


@router.get(
    "/document-summary",
    response_model=list[PersonDocumentSummary],
    summary="Resumen de documentos de personas",
    description="Resume la disponibilidad de documentos de identidad.",
)
async def get_document_summary(
    service: PersonAnalyticsService = Depends(get_person_service),
) -> list[PersonDocumentSummary]:
    """Retrieves summary of person identity document availability.

    Args:
        service: Injected person analytics service.

    Returns:
        list[PersonDocumentSummary]: Document availability breakdown.
    """
    return await service.get_document_summary()
