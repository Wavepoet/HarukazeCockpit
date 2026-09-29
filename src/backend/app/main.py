"""FastAPI application factory and main entrypoint."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.session import check_db_connection, close_db_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for startup and shutdown hooks."""
    is_connected = await check_db_connection()
    if is_connected:
        logger.info("Database connection established successfully.")
    else:
        logger.warning("Database connection probe failed during startup.")

    yield

    # Clean up database connection pool
    await close_db_engine()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app_instance = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        lifespan=lifespan,
    )

    # Register API v1 routes
    app_instance.include_router(api_router, prefix=settings.API_V1_STR)

    return app_instance


app = create_app()
