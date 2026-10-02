"""Business service for infrastructure change runs, CQRS projection, and approvals."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from temporalio.client import Client

from app.core.config import settings
from app.models.change_run import ChangeRun
from app.models.device import DeviceAsset
from app.temporal.client import get_temporal_client
from app.temporal.schemas import (
    ApprovalDecision,
    ApprovalSignalInput,
    CompensationMode,
    DeviceChangeInput,
    RollbackConfirmSignalInput,
)
from app.temporal.workflows.device_change import DeviceChangeWorkflow

logger = logging.getLogger(__name__)


class RunNotFoundError(Exception):
    """Raised when a change run is not found."""


class DeviceNotFoundError(Exception):
    """Raised when target device asset does not exist."""


class RunService:
    """Orchestrates change runs across PostgreSQL and Temporal Server."""

    def __init__(self, temporal_client: Client | None = None) -> None:
        self._temporal_client = temporal_client

    async def _get_client(self) -> Client:
        if self._temporal_client is None:
            self._temporal_client = await get_temporal_client()
        return self._temporal_client

    async def create_run(
        self,
        session: AsyncSession,
        device_id: int,
        commands: list[str],
        operator: str,
        rollback_mode: str = "snapshot",
        undo_commands: list[str] | None = None,
        require_pre_snapshot: bool = True,
        require_post_snapshot: bool = True,
    ) -> ChangeRun:
        """Validate device, insert change_runs record, and asynchronously start Temporal workflow."""
        device = await session.get(DeviceAsset, device_id)
        if not device:
            raise DeviceNotFoundError(f"Device asset #{device_id} not found")

        timestamp_str = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        trace_id = f"run_{timestamp_str}_{uuid.uuid4().hex[:8]}"

        change_run = ChangeRun(
            trace_id=trace_id,
            device_id=device_id,
            operator=operator,
            status="INIT",
            current_step="init",
            progress=0,
            commands_count=len(commands),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        session.add(change_run)
        await session.commit()
        await session.refresh(change_run)

        # Launch Temporal Workflow asynchronously
        client = await self._get_client()
        workflow_input = DeviceChangeInput(
            trace_id=trace_id,
            device_id=device_id,
            commands=commands,
            operator=operator,
            rollback_mode=CompensationMode(rollback_mode) if rollback_mode in ("snapshot", "declarative") else CompensationMode.SNAPSHOT,
            undo_commands=undo_commands or [],
            require_pre_snapshot=require_pre_snapshot,
            require_post_snapshot=require_post_snapshot,
        )

        try:
            await client.start_workflow(
                DeviceChangeWorkflow.run,
                workflow_input,
                id=trace_id,
                task_queue=settings.TEMPORAL_TASK_QUEUE,
            )
            logger.info("Successfully launched DeviceChangeWorkflow with trace_id=%s", trace_id)
        except Exception as exc:
            logger.error("Failed to enqueue Temporal workflow %s: %s", trace_id, exc)
            change_run.status = "FAILED"
            change_run.error_summary = f"Temporal enqueue failure: {exc}"
            await session.commit()
            raise

        return change_run

    async def get_run(self, session: AsyncSession, trace_id: str) -> ChangeRun:
        """Fetch change run projection by trace_id."""
        stmt = select(ChangeRun).where(ChangeRun.trace_id == trace_id)
        result = await session.execute(stmt)
        run = result.scalar_one_or_none()
        if not run:
            raise RunNotFoundError(f"Change run '{trace_id}' not found")
        return run

    async def list_runs(
        self,
        session: AsyncSession,
        device_id: int | None = None,
        status: str | None = None,
        operator: str | None = None,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[ChangeRun], int]:
        """Query paginated change runs with optional filters."""
        stmt = select(ChangeRun)
        count_stmt = select(func.count()).select_from(ChangeRun)

        if device_id is not None:
            stmt = stmt.where(ChangeRun.device_id == device_id)
            count_stmt = count_stmt.where(ChangeRun.device_id == device_id)
        if status is not None:
            stmt = stmt.where(ChangeRun.status == status)
            count_stmt = count_stmt.where(ChangeRun.status == status)
        if operator is not None:
            stmt = stmt.where(ChangeRun.operator == operator)
            count_stmt = count_stmt.where(ChangeRun.operator == operator)

        total_res = await session.execute(count_stmt)
        total = total_res.scalar_one()

        offset = max(0, (page - 1) * limit)
        stmt = stmt.order_by(ChangeRun.created_at.desc()).offset(offset).limit(limit)

        items_res = await session.execute(stmt)
        items = list(items_res.scalars().all())

        return items, total

    async def list_pending_approvals(
        self,
        session: AsyncSession,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[ChangeRun], int]:
        """Fetch all runs awaiting operator approval."""
        return await self.list_runs(session=session, status="AWAITING_APPROVAL", page=page, limit=limit)

    async def submit_approval_decision(
        self,
        session: AsyncSession,
        trace_id: str,
        decision: str,
        approver: str,
        reason: str = "",
    ) -> ChangeRun:
        """Signal operator approval decision to Temporal and update local read model."""
        run = await self.get_run(session, trace_id)

        client = await self._get_client()
        handle = client.get_workflow_handle(trace_id)

        approval_signal = ApprovalSignalInput(
            decision=ApprovalDecision.APPROVED if decision == "APPROVED" else ApprovalDecision.REJECTED,
            approver=approver,
            reason=reason,
        )
        await handle.signal(DeviceChangeWorkflow.handle_approval, approval_signal)

        run.current_step = "approved_by_operator" if decision == "APPROVED" else "rejected_by_operator"
        run.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(run)

        logger.info("Signaled approval decision '%s' for trace_id=%s", decision, trace_id)
        return run

    async def confirm_rollback(
        self,
        session: AsyncSession,
        trace_id: str,
        confirmed: bool,
        operator: str,
        reason: str = "",
    ) -> ChangeRun:
        """Signal operator rollback confirmation to Temporal."""
        run = await self.get_run(session, trace_id)

        client = await self._get_client()
        handle = client.get_workflow_handle(trace_id)

        rollback_signal = RollbackConfirmSignalInput(
            confirmed=confirmed,
            operator=operator,
            reason=reason,
        )
        await handle.signal(DeviceChangeWorkflow.handle_rollback_confirm, rollback_signal)

        run.current_step = "rollback_confirmed" if confirmed else "manual_intervention_confirmed"
        run.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(run)

        logger.info("Signaled rollback confirm '%s' for trace_id=%s", confirmed, trace_id)
        return run
