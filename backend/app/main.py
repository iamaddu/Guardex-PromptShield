"""
PromptShield API — application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

This module only wires things together (settings, logging, CORS,
routers, exception handlers). Actual behavior lives in `app/api`,
`app/services`, and `app/schemas`.
"""

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
"""
PromptShield API — application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

This module only wires things together (settings, logging, CORS,
routers, exception handlers). Actual behavior lives in `app/api`,
`app/services`, and `app/schemas`.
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
from app.schemas.common import RootResponse

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="LLM Security Testing Framework — API foundation.",
    )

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

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.api_v1 import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.schemas.common import RootResponse

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="LLM Security Testing Framework — API foundation.",
    )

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
