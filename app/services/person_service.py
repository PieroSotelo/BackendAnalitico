"""Person service facade delegating to the analytics implementation."""

from app.services.analytics.person_service import PersonAnalyticsService as PersonService

__all__ = ["PersonService"]
