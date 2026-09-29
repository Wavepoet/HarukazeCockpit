"""Temporal Activity: Audit logging for workflow transitions and execution results."""

from __future__ import annotations

import json
import logging

from temporalio import activity

from app.db.session import AsyncSessionLocal
from app.services.audit_service import AuditService
from app.temporal.schemas import AuditActivityInput, AuditActivityResult

logger = logging.getLogger(__name__)


@activity.defn(name="record_workflow_audit")
async def record_workflow_audit(params: AuditActivityInput) -> AuditActivityResult:
    """Persist structured audit record for workflow execution milestone."""
    logger.info(
        "Recording workflow audit for trace_id=%s, device_id=%d, status=%s",
        params.trace_id,
        params.device_id,
        params.status,
    )

    async with AsyncSessionLocal() as session:
        try:
            audit_svc = AuditService()
            details_str = json.dumps(params.details, ensure_ascii=False) if params.details else None
            entry = await audit_svc.record_audit_event(
                session=session,
                operator=params.operator,
                command=f"Workflow [{params.trace_id}] milestone: {params.status}",
                judgment_action=params.status,
                device_id=params.device_id,
                trace_id=params.trace_id,
                output_snippet=details_str[:255] if details_str else None,
            )
            await session.commit()
            return AuditActivityResult(
                recorded=True,
                audit_id=entry.id,
            )
        except Exception as exc:  # noqa: BLE001
            await session.rollback()
            logger.error("Failed to record workflow audit: %s", exc)
            return AuditActivityResult(
                recorded=False,
                error=str(exc),
            )
