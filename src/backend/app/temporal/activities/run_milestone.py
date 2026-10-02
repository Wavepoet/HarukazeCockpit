"""Temporal Activity: Project workflow milestones into change_runs table."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from temporalio import activity

from app.db.session import AsyncSessionLocal
from app.models.change_run import ChangeRun
from app.temporal.schemas import MilestoneActivityInput, MilestoneActivityResult

logger = logging.getLogger(__name__)


@activity.defn(name="record_run_milestone")
async def record_run_milestone(params: MilestoneActivityInput) -> MilestoneActivityResult:
    """Persist workflow milestone transition into change_runs table."""
    logger.info(
        "Recording milestone for trace_id=%s, status=%s, progress=%d",
        params.trace_id,
        params.status,
        params.progress,
    )

    async with AsyncSessionLocal() as session:
        try:
            stmt = pg_insert(ChangeRun).values(
                trace_id=params.trace_id,
                device_id=params.device_id,
                operator=params.operator,
                status=params.status,
                current_step=params.current_step,
                progress=params.progress,
                commands_count=params.commands_count,
                snapshot_diff_ref=params.snapshot_diff_ref,
                log_file_path=params.log_file_path,
                error_summary=params.error_summary,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            update_dict: dict[str, object] = {
                "status": params.status,
                "current_step": params.current_step,
                "progress": params.progress,
                "updated_at": datetime.now(UTC),
            }
            if params.commands_count > 0:
                update_dict["commands_count"] = params.commands_count
            if params.snapshot_diff_ref:
                update_dict["snapshot_diff_ref"] = params.snapshot_diff_ref
            if params.log_file_path:
                update_dict["log_file_path"] = params.log_file_path
            if params.error_summary is not None:
                update_dict["error_summary"] = params.error_summary

            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=[ChangeRun.trace_id],
                set_=update_dict,
            )
            await session.execute(upsert_stmt)
            await session.commit()
            return MilestoneActivityResult(recorded=True)
        except Exception as exc:  # noqa: BLE001
            await session.rollback()
            logger.error("Failed to record milestone for trace_id=%s: %s", params.trace_id, exc)
            return MilestoneActivityResult(recorded=False, error=str(exc))
