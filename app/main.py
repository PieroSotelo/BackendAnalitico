"""Main application entrypoint for the analytics API."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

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
from app.routes.operations_router import router as operations_router
from app.routes.supplier_router import router as supplier_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Manages application startup and shutdown lifecycle events.

    Args:
        _: Active FastAPI application instance.

    Yields:
        None: Yields execution control while the application is active.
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://losqueensagro-piero.s3-website-us-east-1.amazonaws.com",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
async def root_redirect() -> RedirectResponse:
    """Redirects the root URL directly to the interactive Swagger UI.

    Returns:
        RedirectResponse: Redirection response pointing to /docs.
    """
    return RedirectResponse(url="/docs")


@app.get("/redoc", include_in_schema=False)
async def redoc_redirect() -> RedirectResponse:
    """Redirects any /redoc navigation attempt directly to Swagger UI.

    Returns:
        RedirectResponse: Redirection response pointing to /docs.
    """
    return RedirectResponse(url="/docs")


app.include_router(supplier_router)
app.include_router(product_router)
app.include_router(person_router)
app.include_router(operations_router)
