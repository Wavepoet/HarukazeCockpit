"""Command Audit Log query and real-time SSE event streaming API controller."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.audit import AuditLogPageResponse, AuditLogResponse
from app.services.audit_service import AuditService, get_audit_broadcaster

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


def get_audit_service() -> AuditService:
    """Dependency injector for AuditService."""
    return AuditService()


@router.get(
    "",
    response_model=AuditLogPageResponse,
    summary="Query historical audit logs",
)
async def list_audit_logs(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[AuditService, Depends(get_audit_service)],
    device_id: int | None = Query(None, description="Filter by device ID"),
    operator: str | None = Query(None, description="Filter by operator username or Agent persona"),
    judgment_action: str | None = Query(None, description="Filter by action: ALLOW, BLOCK, REQUIRE_APPROVAL"),
    limit: int = Query(50, ge=1, le=200, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
) -> AuditLogPageResponse:
    """Retrieve historical command execution audit entries."""
    entries, total = await service.list_audit_logs(
        session=session,
        device_id=device_id,
        operator=operator,
        judgment_action=judgment_action,
        limit=limit,
        offset=offset,
    )
    items = [AuditLogResponse.model_validate(e) for e in entries]
    return AuditLogPageResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/stream",
    summary="Real-time Server-Sent Events (SSE) audit log stream",
    response_class=StreamingResponse,
)
async def stream_audit_logs(
    request: Request,
    max_events: int | None = Query(None, description="Maximum events to stream before closing (useful for testing)"),
) -> StreamingResponse:
    """Subscribes to live command execution and security interception events via SSE (text/event-stream)."""
    broadcaster = get_audit_broadcaster()

    async def event_generator() -> AsyncGenerator[str, None]:
        # Initial heartbeat / handshake event
        yield f"event: connect\ndata: {json.dumps({'message': 'Connected to hzrukazeCockpit live audit stream'})}\n\n"
        count = 1
        if max_events is not None and count >= max_events:
            return

        try:
            async for event in broadcaster.subscribe():
                if await request.is_disconnected():
                    break
                if event.get("event_type") == "keepalive":
                    yield ": keepalive\n\n"
                else:
                    payload = json.dumps(event)
                    yield f"event: audit\ndata: {payload}\n\n"
                    count += 1
                    if max_events is not None and count >= max_events:
                        break
        except (asyncio.CancelledError, GeneratorExit):
            logger.debug("SSE client connection closed")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
