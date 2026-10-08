"""Reglas de negocio para indicadores que integran SQL Server y MongoDB."""

from datetime import date

from app.models.analytics_model import IndicatorResponse, TopProductData
from app.repositories.product_repository import ProductRepository
from app.repositories.sales_repository import SalesRepository


class AnalyticsService:
    """Combina el agregado transaccional con el catalogo maestro."""

    def __init__(
        self,
        sales_repository: SalesRepository,
        product_repository: ProductRepository,
    ) -> None:
        self.sales_repository = sales_repository
        self.product_repository = product_repository

    async def get_top_product(self, month: date) -> IndicatorResponse | None:
        """Obtiene el producto mas vendido y sus datos descriptivos de MongoDB."""

        sales = self.sales_repository.get_top_product(month)
        if sales is None:
            return None
        product = await self.product_repository.get_product_by_id(sales["product_id"])
        if product is None:
            raise LookupError(
                f"No existe el producto {sales['product_id']} en MongoDB."
            )
        return IndicatorResponse(
            indicator="top_product_month",
            title="Producto más vendido del mes",
            chart_type="card",
            data=TopProductData(
                product_id=sales["product_id"],
                product=product.get("name", "Sin nombre"),
                category=product.get("category"),
                quantity=sales["total_quantity"],
            ),
            sources=["SQL Server", "MongoDB"],
            month=month,
        )
