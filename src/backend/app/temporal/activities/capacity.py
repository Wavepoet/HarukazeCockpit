"""Temporal Activity: Approval queue capacity tracking and FIFO backpressure eviction."""

from __future__ import annotations

import logging

from sqlalchemy import desc, func, select
from temporalio import activity

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.audit_log import CommandAuditLog
from app.temporal.client import get_temporal_client

logger = logging.getLogger(__name__)


@activity.defn(name="enforce_approval_capacity")
async def enforce_approval_capacity(current_trace_id: str) -> None:
    """Check pending approval queue count and evict oldest unapproved workflow if over threshold."""
    logger.info(
        "Enforcing approval capacity backpressure for trace_id=%s (limit=%d)",
        current_trace_id,
        settings.TEMPORAL_MAX_PENDING_APPROVALS,
    )

    terminal_actions = [
        "APPROVED",
        "REJECTED",
        "EXPIRED",
        "DRIFT_ABORT",
        "COMPLETED",
        "FAILED",
        "ROLLED_BACK",
        "MANUAL_INTERVENTION",
        "COMPENSATE_FAILED",
    ]

    async with AsyncSessionLocal() as session:
        # Subquery for trace_ids that have reached a terminal state
        closed_subq = (
            select(CommandAuditLog.trace_id)
            .where(CommandAuditLog.judgment_action.in_(terminal_actions))
            .distinct()
        )

        # Find all pending approvals not in closed_subq
        pending_stmt = (
            select(CommandAuditLog.trace_id, func.min(CommandAuditLog.created_at).label("first_seen"))
            .where(
                CommandAuditLog.judgment_action == "AWAITING_APPROVAL",
                CommandAuditLog.trace_id.is_not(None),
                CommandAuditLog.trace_id.not_in(closed_subq),
            )
            .group_by(CommandAuditLog.trace_id)
            .order_by(desc("first_seen"))  # latest first, oldest at the end
        )

        res = await session.execute(pending_stmt)
        pending_list = res.all()
        current_count = len(pending_list)

        logger.info(
            "Current pending approval queue size: %d / %d",
            current_count,
            settings.TEMPORAL_MAX_PENDING_APPROVALS,
        )

        if current_count >= settings.TEMPORAL_MAX_PENDING_APPROVALS and pending_list:
            # The oldest pending approval is the last element
            oldest_trace_id, _ = pending_list[-1]
            if oldest_trace_id != current_trace_id:
                logger.warning(
                    "Approval queue saturated (%d >= %d). Evicting oldest pending workflow: %s",
                    current_count,
                    settings.TEMPORAL_MAX_PENDING_APPROVALS,
                    oldest_trace_id,
                )
                try:
                    client = await get_temporal_client()
                    handle = client.get_workflow_handle(f"device-change-{oldest_trace_id}")
                    await handle.signal("expire_signal")
                    logger.info("Sent expire_signal to oldest workflow %s", oldest_trace_id)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Failed to signal eviction to workflow %s: %s", oldest_trace_id, exc)
