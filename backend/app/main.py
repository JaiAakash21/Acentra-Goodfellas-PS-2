"""CareBridge FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import (
    BodySizeLimitMiddleware,
    CorrelationIdMiddleware,
    CsrfMiddleware,
    SecurityHeadersMiddleware,
)
from app.db.session import verify_mysql_connection

logger = get_logger("carebridge.startup")

DESCRIPTION = """
CareBridge turns a **synthetic** hospital discharge summary into a trackable,
evidence-linked follow-up plan.

**Boundaries.** CareBridge organizes and explains instructions that are already
present in a discharge summary. It does not diagnose, prescribe, change
medication, recommend treatment, or guarantee a provider match. Anything
unclear, conflicting or clinically sensitive is routed to a human reviewer at
the hospital before a patient ever sees it as a task.

All patient, provider and facility data in this deployment is synthetic.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)

    # Hard-fail on unsafe configuration before serving a single request.
    warnings = settings.validate_runtime()
    for w in warnings:
        logger.warning(w)

    info = verify_mysql_connection()
    logger.info(
        f"MySQL connected: {info['server_version']} db={info['database']} "
        f"engine={info['default_storage_engine']}"
    )
    logger.info(f"Extraction engine: {settings.effective_extraction_engine}")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="CareBridge API",
        description=DESCRIPTION,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(CsrfMiddleware)
    app.add_middleware(BodySizeLimitMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Correlation-Id"],
        expose_headers=["X-Correlation-Id"],
        max_age=600,
    )

    register_exception_handlers(app)

    # Routers are imported here so module import order stays simple.
    from app.api.v1.routers import (  # noqa: PLC0415
        admin,
        agent_runs,
        assistant,
        cases,
        evidence,
        health,
        notifications,
        patients,
        providers,
        reviews,
        tasks,
    )
    from app.api.v1.routers import auth as auth_router  # noqa: PLC0415

    app.include_router(health.router)
    prefix = settings.api_prefix
    app.include_router(auth_router.router, prefix=prefix)
    app.include_router(patients.router, prefix=prefix)
    app.include_router(cases.router, prefix=prefix)
    app.include_router(agent_runs.router, prefix=prefix)
    app.include_router(tasks.router, prefix=prefix)
    app.include_router(reviews.router, prefix=prefix)
    app.include_router(providers.router, prefix=prefix)
    app.include_router(evidence.router, prefix=prefix)
    app.include_router(assistant.router, prefix=prefix)
    app.include_router(notifications.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "service": "CareBridge API",
            "version": "1.0.0",
            "docs": "/docs",
            "notice": "Synthetic data only. Not a medical device. Not clinical advice.",
        }

    return app


app = create_app()
