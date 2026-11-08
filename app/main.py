"""Main application entrypoint for the analytics API."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config.swagger import (
    DOCS_URL,
    OPENAPI_URL,
    SWAGGER_DESCRIPTION,
    SWAGGER_TITLE,
    SWAGGER_VERSION,
)
from app.database.mongodb import close_mongodb
from app.routes.person_router import router as person_router
from app.routes.product_router import router as product_router
from app.routes.supplier_router import router as supplier_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Manages application lifecycle events.

    Args:
        _: The FastAPI application instance.

    Yields:
        None: Yields control during application execution.
    """
    yield
    await close_mongodb()


app = FastAPI(
    title=SWAGGER_TITLE,
    description=SWAGGER_DESCRIPTION,
    version=SWAGGER_VERSION,
    docs_url=DOCS_URL,
    openapi_url=OPENAPI_URL,
    redoc_url=None,
    lifespan=lifespan,
)

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
async def root_redirect() -> RedirectResponse:
    """Redirects the root URL directly to Swagger UI documentation."""
    return RedirectResponse(url="/docs")


@app.get("/redoc", include_in_schema=False)
async def redoc_redirect() -> RedirectResponse:
    """Redirects the redoc URL directly to Swagger UI documentation."""
    return RedirectResponse(url="/docs")


app.include_router(supplier_router)
app.include_router(product_router)
app.include_router(person_router)
