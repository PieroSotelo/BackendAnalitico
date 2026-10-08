from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database.mongodb import close_mongodb
from app.routes.person_router import router as person_router
from app.routes.product_router import router as product_router
from app.routes.supplier_router import router as supplier_router
from app.routes.analytics_router import router as analytics_router


@asynccontextmanager
async def lifespan(_: FastAPI):
	"""Libera el cliente de MongoDB al apagar FastAPI."""

	yield
	await close_mongodb()


app = FastAPI(
	title="Los Queens Agro API",
	description="API de analitica para proveedores.",
	version="1.0.0",
	lifespan=lifespan,
)
app.include_router(supplier_router)
app.include_router(product_router)
app.include_router(person_router)
app.include_router(analytics_router)
