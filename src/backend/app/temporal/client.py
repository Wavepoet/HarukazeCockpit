"""Temporal client connection manager, connection pooling, and health check."""

import asyncio
import logging

from temporalio.client import Client
from temporalio.contrib.pydantic import pydantic_data_converter

from app.core.config import settings

logger = logging.getLogger(__name__)

_temporal_client: Client | None = None
_client_lock = asyncio.Lock()


async def get_temporal_client(
    target_host: str | None = None,
    namespace: str | None = None,
    max_retries: int = 3,
    retry_delay_seconds: float = 1.0,
) -> Client:
    """Acquire a shared Temporal Client instance with exponential retry and connection caching."""
    global _temporal_client

    if _temporal_client is not None:
        return _temporal_client

    async with _client_lock:
        if _temporal_client is not None:
            return _temporal_client

        host = target_host or settings.TEMPORAL_HOST
        ns = namespace or settings.TEMPORAL_NAMESPACE

        last_error: BaseException | None = None
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(
                    "Connecting to Temporal Server at %s (namespace: %s, attempt %d/%d)...",
                    host,
                    ns,
                    attempt,
                    max_retries,
                )
                client = await Client.connect(
                    target_host=host,
                    namespace=ns,
                    data_converter=pydantic_data_converter,
                )
                _temporal_client = client
                logger.info("Successfully connected to Temporal Server at %s", host)
                return _temporal_client
            except (OSError, RuntimeError, ConnectionError) as exc:
                last_error = exc
                logger.warning(
                    "Failed to connect to Temporal at %s (attempt %d/%d): %s",
                    host,
                    attempt,
                    max_retries,
                    exc,
                )
                if attempt < max_retries:
                    await asyncio.sleep(retry_delay_seconds * (2 ** (attempt - 1)))
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning(
                    "Unexpected error connecting to Temporal at %s (attempt %d/%d): %s",
                    host,
                    attempt,
                    max_retries,
                    exc,
                )
                if attempt < max_retries:
                    await asyncio.sleep(retry_delay_seconds * (2 ** (attempt - 1)))

        logger.error("All connection attempts to Temporal at %s failed.", host)
        raise ConnectionError(f"Could not connect to Temporal at {host}: {last_error}") from last_error


async def check_temporal_health(target_host: str | None = None) -> bool:
    """Verify connectivity to Temporal Server."""
    try:
        client = await get_temporal_client(target_host=target_host, max_retries=1)
        resp = await client.service_client.check_health()
        return resp is not None
    except Exception as exc:  # noqa: BLE001
        logger.warning("Temporal health check failed: %s", exc)
        return False


async def close_temporal_client() -> None:
    """Reset the cached Temporal client connection."""
    global _temporal_client
    async with _client_lock:
        _temporal_client = None
        logger.info("Temporal client connection closed/reset.")
