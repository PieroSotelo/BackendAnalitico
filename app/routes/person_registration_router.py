"""HTTP route for the person registration trend."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.config.constants import (
    DEFAULT_ANALYTICS_MONTHS,
    MAX_ANALYTICS_MONTHS,
    MIN_ANALYTICS_MONTHS,
)
from app.models.person_model import PersonRegistrationTrend
from app.routes.person_dependencies import get_person_service
from app.services.analytics.person_service import PersonAnalyticsService

router = APIRouter()
MonthsQuery = Annotated[
    int,
    Query(
        ge=MIN_ANALYTICS_MONTHS,
        le=MAX_ANALYTICS_MONTHS,
        description="Cantidad de meses calendario, incluyendo el mes actual",
    ),
]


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
    months: MonthsQuery = DEFAULT_ANALYTICS_MONTHS,
    service: PersonAnalyticsService = Depends(get_person_service),
) -> PersonRegistrationTrend:
    """Retrieves monthly person registrations and the count excluded for dates.

    Args:
        months: Number of calendar months to include ending on current month.
        service: Injected person analytics service.

    Returns:
        PersonRegistrationTrend: Monthly registration counts and excluded total.
    """
    return await service.get_registration_trend(months)
