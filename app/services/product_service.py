"""Product service facade delegating to the analytics implementation."""

from app.services.analytics.product_service import (
    ProductAnalyticsService as ProductService,
)

__all__ = ["ProductService"]
