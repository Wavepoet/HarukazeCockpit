"""FastAPI application factory and main entrypoint."""

import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import check_db_connection, close_db_engine, engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for startup and shutdown hooks."""
    is_connected = await check_db_connection()
    if is_connected:
        logger.info("Database connection established successfully.")
        try:
            async with engine.begin() as conn:
                import app.models  # noqa: F401
                await conn.run_sync(Base.metadata.create_all)
            logger.info("Database schema synchronized.")

            # Load baseline rules and custom groups from DB on startup
            try:
                from app.db.session import async_session_maker
                from app.rules.engine import get_shared_engine
                from app.rules.sync import RuleSyncService

                async with async_session_maker() as db_sess:
                    sync_service = RuleSyncService()
                    await sync_service.seed_rules_from_yaml(db_sess, overwrite=False)
                    await sync_service.refresh_engine_from_db(db_sess, get_shared_engine())

                    # Bootstrap initial admin user
                    from app.services.user_service import UserService

                    await UserService.bootstrap_admin_user(db_sess)
                logger.info("Shared RuleEngine and Admin account initialized successfully.")
            except Exception as sync_exc:  # noqa: BLE001
                logger.warning("Could not initialize RuleEngine during startup: %s", sync_exc)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not synchronize database schema: %s", exc)
    else:
        logger.warning("Database connection probe failed during startup.")

    worker_task: asyncio.Task[None] | None = None
    worker_stop_event: asyncio.Event | None = None
    if settings.EMBEDDED_WORKER:
        logger.info("EMBEDDED_WORKER enabled: spawning in-process Temporal worker...")
        from app.temporal.worker import run_worker

        worker_stop_event = asyncio.Event()
        worker_task = asyncio.create_task(run_worker(stop_event=worker_stop_event))

    yield

    if worker_stop_event is not None and worker_task is not None:
        logger.info("Stopping embedded Temporal worker...")
        worker_stop_event.set()
        try:
            await asyncio.wait_for(worker_task, timeout=5.0)
        except (TimeoutError, asyncio.CancelledError):
            logger.warning("Embedded worker shutdown timed out or cancelled.")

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

    # Configure CORS for frontend dashboard development
    app_instance.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register API v1 routes
    app_instance.include_router(api_router, prefix=settings.API_V1_STR)

    # Register WebSocket v1 routes
    from app.api.v1.pty import ws_router

    app_instance.include_router(ws_router)

    return app_instance


app = create_app()
