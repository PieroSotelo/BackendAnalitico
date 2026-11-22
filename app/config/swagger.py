"""Swagger and OpenAPI configuration module."""

from typing import Any

SWAGGER_TITLE = "Los Queens Agro API"
SWAGGER_DESCRIPTION = (
    "Analytics API for products, persons, suppliers, sales, stock, and movements."
)
SWAGGER_VERSION = "1.0.0"
DOCS_URL = "/docs"
OPENAPI_URL = "/openapi.json"
SWAGGER_JSON_PATH = "app/static/swagger.json"


def get_swagger_metadata() -> dict[str, Any]:
    """Retrieves metadata configuration for OpenAPI and Swagger.

    Returns:
        dict[str, Any]: Dictionary containing title, description, and version.
    """
    return {
        "title": SWAGGER_TITLE,
        "description": SWAGGER_DESCRIPTION,
        "version": SWAGGER_VERSION,
        "docs_url": DOCS_URL,
        "openapi_url": OPENAPI_URL,
    }
