"""Structured audit logging service and real-time SSE event broadcaster."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.sanitizer import sanitize_dict, sanitize_text
from app.models.audit_log import CommandAuditLog

logger = logging.getLogger(__name__)


class AuditLogBroadcaster:
    """In-memory Pub/Sub event broadcaster for SSE real-time streaming."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)

    async def broadcast(self, event: dict[str, Any]) -> None:
        """Broadcast sanitized event to all active subscriber queues."""
        if not self._subscribers:
            return

        sanitized_event = sanitize_dict(event)
        # Ensure timestamp is ISO string
        if "timestamp" not in sanitized_event:
            sanitized_event["timestamp"] = datetime.now(UTC).isoformat()

        for queue in list(self._subscribers):
            try:
                queue.put_nowait(sanitized_event)
            except asyncio.QueueFull:
                # Discard oldest message if client is lagging behind
                try:
                    queue.get_nowait()
                    queue.put_nowait(sanitized_event)
                except (asyncio.QueueEmpty, asyncio.QueueFull):
                    logger.debug("Subscriber queue discard skipped")

    async def subscribe(self) -> AsyncGenerator[dict[str, Any], None]:
        """Subscribe to live audit events as an asynchronous generator."""
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self._subscribers.add(queue)
        logger.debug("New SSE subscriber attached. Total: %d", len(self._subscribers))

        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=2.0)
                    yield event
                except TimeoutError:
                    yield {"event_type": "keepalive"}
        finally:
            self._subscribers.discard(queue)
            logger.debug("SSE subscriber disconnected. Remaining: %d", len(self._subscribers))


_broadcaster_singleton: AuditLogBroadcaster | None = None


def get_audit_broadcaster() -> AuditLogBroadcaster:
    global _broadcaster_singleton
    if _broadcaster_singleton is None:
        _broadcaster_singleton = AuditLogBroadcaster()
    return _broadcaster_singleton


class AuditService:
    """Service handling audit trail persistence and real-time distribution."""

    def __init__(self, broadcaster: AuditLogBroadcaster | None = None):
        self.broadcaster = broadcaster or get_audit_broadcaster()

    async def record_audit_event(
        self,
        session: AsyncSession,
        operator: str,
        command: str,
        judgment_action: str = "ALLOW",
        device_id: int | None = None,
        trace_id: str | None = None,
        matched_rule_id: str | None = None,
        exit_code: int | None = None,
        duration_ms: int | None = None,
        log_file_path: str | None = None,
        output_snippet: str | None = None,
    ) -> CommandAuditLog:
        """Save a sanitized audit record to database and broadcast to real-time subscribers."""
        sanitized_cmd = sanitize_text(command)
        sanitized_out = sanitize_text(output_snippet) if output_snippet else None

        audit_entry = CommandAuditLog(
            trace_id=trace_id,
            device_id=device_id,
            operator=operator,
            command=sanitized_cmd,
            matched_rule_id=matched_rule_id,
            judgment_action=judgment_action,
            exit_code=exit_code,
            duration_ms=duration_ms,
            log_file_path=log_file_path,
            output_snippet=sanitized_out,
        )

        session.add(audit_entry)
        await session.flush()
        await session.refresh(audit_entry)

        # Broadcast event to active SSE streams
        event = {
            "event_type": "audit_log",
            "id": audit_entry.id,
            "created_at": (
                audit_entry.created_at.isoformat()
                if audit_entry.created_at
                else datetime.now(UTC).isoformat()
            ),
            "trace_id": audit_entry.trace_id,
            "device_id": audit_entry.device_id,
            "operator": audit_entry.operator,
            "command": audit_entry.command,
            "matched_rule_id": audit_entry.matched_rule_id,
            "judgment_action": audit_entry.judgment_action,
            "exit_code": audit_entry.exit_code,
            "duration_ms": audit_entry.duration_ms,
            "output_snippet": audit_entry.output_snippet,
        }
        await self.broadcaster.broadcast(event)

        return audit_entry

    async def list_audit_logs(
        self,
        session: AsyncSession,
        device_id: int | None = None,
        operator: str | None = None,
        judgment_action: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CommandAuditLog], int]:
        """Query audit log entries with optional filters and total count."""
        stmt = select(CommandAuditLog)
        count_stmt = select(func.count(CommandAuditLog.id))

        if device_id is not None:
            stmt = stmt.where(CommandAuditLog.device_id == device_id)
            count_stmt = count_stmt.where(CommandAuditLog.device_id == device_id)
        if operator is not None:
            stmt = stmt.where(CommandAuditLog.operator == operator)
            count_stmt = count_stmt.where(CommandAuditLog.operator == operator)
        if judgment_action is not None:
            stmt = stmt.where(CommandAuditLog.judgment_action == judgment_action)
            count_stmt = count_stmt.where(CommandAuditLog.judgment_action == judgment_action)

        total_res = await session.execute(count_stmt)
        total = total_res.scalar_one()

        stmt = stmt.order_by(desc(CommandAuditLog.id)).limit(limit).offset(offset)
        result = await session.execute(stmt)
        entries = list(result.scalars().all())

        return entries, total
