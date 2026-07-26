"""
PromptShield API — application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

This module only wires things together (settings, logging, CORS,
database init, routers, exception handlers). Actual behavior lives in
`app/api`, `app/services`, and `app/schemas`.
"""

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.api_v1 import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.base import init_db
from app.schemas.common import RootResponse
from app.services import semantic_service
from app.services.auth_service import seed_initial_admin

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="LLM Security Testing Framework — API foundation.",
    )

    # --- Database ---
    # Creates promptshield.db (or the configured PostgreSQL schema) and
    # every table on first run. Safe to call on every startup -- it
    # only creates what's missing. Also triggered as a side effect of
    # importing `app.db.base` (see that module), so this call is
    # redundant in practice but kept explicit here for clarity and so
    # app startup doesn't silently depend on import order.
    init_db()

    # --- Auth bootstrap ---
    # Creates one Admin account from INITIAL_ADMIN_EMAIL /
    # INITIAL_ADMIN_PASSWORD if the `users` table is still empty --
    # otherwise a no-op. See `app/services/auth_service.py::seed_initial_admin`.
    seed_initial_admin()

    # --- Semantic model warm-up ---
    # HybridVerdictEngine and LLMVerdictEngine both call SemanticService,
    # which lazily loads `all-MiniLM-L6-v2` (+ TensorFlow/PyTorch import
    # overhead) on first use -- that load can take anywhere from several
    # seconds to a couple of minutes. Doing it here, blocking, during
    # startup means that cost is paid once before the server accepts
    # traffic, instead of stalling the middle of whatever execution
    # happens to run first. See `semantic_service.warm_up()` for details.
    if settings.VERDICT_ENGINE in ("hybrid", "llm_hybrid"):
        logger.info("Pre-warming semantic similarity model (VERDICT_ENGINE=%s)...", settings.VERDICT_ENGINE)
        semantic_service.warm_up()

    # --- CORS ---
    # Origins are read from the environment (BACKEND_CORS_ORIGINS).
    # No wildcard "*" is used, even in development, so this config is
    # safe to promote to staging/production as-is.
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["*"],
        )
    else:
        logger.warning(
            "BACKEND_CORS_ORIGINS is empty — no cross-origin requests will be allowed. "
            "Set it in your .env for local frontend development."
        )

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", response_model=RootResponse, tags=["Root"])
    def read_root() -> RootResponse:
        return RootResponse(
            message=f"{settings.APP_NAME} is running.",
            version=settings.APP_VERSION,
            docs_url="/docs",
        )

    logger.info("%s (%s) initialized", settings.APP_NAME, settings.ENVIRONMENT)
    return app


app = create_app()