"""Main application entrypoint for the analytics API."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import asyncio
import logging
import os
import time

from aiokafka import AIOKafkaConsumer
from fastapi import FastAPI, Request, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from app.config.swagger import (
    DOCS_URL,
    OPENAPI_URL,
    SWAGGER_DESCRIPTION,
    SWAGGER_TITLE,
    SWAGGER_VERSION,
)
from app.database.mongodb import close_mongodb, get_database
from app.routes.person_router import router as person_router
from app.routes.product_router import router as product_router
from app.routes.operations_router import router as operations_router
from app.routes.supplier_router import router as supplier_router


logger = logging.getLogger(__name__)


async def consume_kafka_events() -> None:
    """Consumes transaction events from Kafka and stores them in MongoDB."""
    servers = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS",
        "kafka-service.monitoring.svc.cluster.local:9092",
    )
    while True:
        consumer = AIOKafkaConsumer(
            "transacciones-eventos",
            bootstrap_servers=servers,
            group_id="ba-analytics-group",
            auto_offset_reset="earliest",
        )
        try:
            await consumer.start()
            print(f"[KAFKA-BA] Conectado a Kafka en {servers}", flush=True)
            async for msg in consumer:
                payload = msg.value.decode("utf-8", errors="replace")
                print(f"[KAFKA-BA] Evento recibido: {payload}", flush=True)
                try:
                    db = get_database()
                    await db["kafka_events"].insert_one({"raw": payload})
                except Exception as db_exc:
                    logger.warning("Error guardando evento Kafka en MongoDB: %s", db_exc)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.warning("Kafka no disponible (%s), reintentando en 5s...", exc)
            await asyncio.sleep(5)
        finally:
            await consumer.stop()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Manages application startup and shutdown lifecycle events.

    Args:
        _: Active FastAPI application instance.

    Yields:
        None: Yields execution control while the application is active.
    """
    kafka_task = asyncio.create_task(consume_kafka_events())
    yield
    kafka_task.cancel()
    try:
        await kafka_task
    except asyncio.CancelledError:
        pass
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

cors_origins_raw = os.getenv("CORS_ALLOWED_ORIGINS", "*")
cors_allowed_origins = [
    origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()
] or ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_allowed_origins,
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

HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
)


@app.middleware("http")
async def prometheus_middleware(request: Request, call_next):
    """Records HTTP request count and latency for Prometheus."""
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    path = request.url.path
    if path != "/metrics":
        HTTP_REQUESTS.labels(request.method, path, str(response.status_code)).inc()
        HTTP_LATENCY.labels(request.method, path).observe(elapsed)
    return response


@app.get("/metrics", include_in_schema=False)
async def metrics() -> Response:
    """Exposes Prometheus metrics endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
