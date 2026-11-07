"""Supplier service facade delegating to the analytics implementation."""

from app.services.analytics.supplier_service import (
    SupplierAnalyticsService as SupplierService,
)

__all__ = ["SupplierService"]
