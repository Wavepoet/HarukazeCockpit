"""Change runs management and real-time SSE progress streaming API controller."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.run import (
    RollbackConfirmRequest,
    RunCreateRequest,
    RunPageResponse,
    RunResponse,
)
from app.services.run_service import DeviceNotFoundError, RunNotFoundError, RunService
from app.temporal.client import get_temporal_client
from app.temporal.workflows.device_change import DeviceChangeWorkflow

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/runs", tags=["runs"])


def get_run_service() -> RunService:
    """Dependency injector for RunService."""
    return RunService()


@router.post(
    "",
    response_model=RunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit an asynchronous change run",
)
async def create_run(
    payload: RunCreateRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[RunService, Depends(get_run_service)],
) -> RunResponse:
    """Validate device, enqueue DeviceChangeWorkflow in Temporal, and return 202 Accepted."""
    try:
        run = await service.create_run(
            session=session,
            device_id=payload.device_id,
            commands=payload.commands,
            operator=payload.operator,
            rollback_mode=payload.rollback_mode,
            undo_commands=payload.undo_commands,
            require_pre_snapshot=payload.require_pre_snapshot,
            require_post_snapshot=payload.require_post_snapshot,
        )
        response.headers["Location"] = f"/api/v1/runs/{run.trace_id}"
        return RunResponse.model_validate(run)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("Failed to submit change run: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initialize change workflow: {exc}",
        ) from exc


@router.get(
    "",
    response_model=RunPageResponse,
    status_code=status.HTTP_200_OK,
    summary="List paginated change runs",
)
async def list_runs(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[RunService, Depends(get_run_service)],
    device_id: Annotated[int | None, Query(description="Filter by device ID")] = None,
    run_status: Annotated[str | None, Query(alias="status", description="Filter by status")] = None,
    operator: Annotated[str | None, Query(description="Filter by operator")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Page limit")] = 50,
) -> RunPageResponse:
    """Query paginated change runs with optional filters."""
    items, total = await service.list_runs(
        session=session,
        device_id=device_id,
        status=run_status,
        operator=operator,
        page=page,
        limit=limit,
    )
    return RunPageResponse(
        total=total,
        items=[RunResponse.model_validate(item) for item in items],
        page=page,
        limit=limit,
    )


@router.get(
    "/{trace_id}",
    response_model=RunResponse,
    status_code=status.HTTP_200_OK,
    summary="Get single change run details",
)
async def get_run(
    trace_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[RunService, Depends(get_run_service)],
) -> RunResponse:
    """Retrieve detailed state of a single change run by trace ID."""
    try:
        run = await service.get_run(session, trace_id)
        return RunResponse.model_validate(run)
    except RunNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/{trace_id}/rollback-confirm",
    response_model=RunResponse,
    status_code=status.HTTP_200_OK,
    summary="Confirm or reject Saga rollback for failed execution",
)
async def confirm_rollback(
    trace_id: str,
    payload: RollbackConfirmRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[RunService, Depends(get_run_service)],
) -> RunResponse:
    """Send rollback confirmation or manual intervention choice to suspended workflow."""
    try:
        run = await service.confirm_rollback(
            session=session,
            trace_id=trace_id,
            confirmed=payload.confirmed,
            operator=payload.operator,
            reason=payload.reason,
        )
        return RunResponse.model_validate(run)
    except RunNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("Failed to signal rollback confirmation for %s: %s", trace_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to dispatch rollback signal: {exc}",
        ) from exc


async def _stream_run_progress(trace_id: str, timeout_seconds: float = 600.0) -> AsyncGenerator[str, None]:
    """Poll Temporal workflow query and stream progress updates over SSE."""
    try:
        client = await get_temporal_client()
        handle = client.get_workflow_handle(trace_id)
    except Exception as exc:  # noqa: BLE001
        yield f"event: error\ndata: {json.dumps({'error': f'Failed to attach to workflow: {exc}'})}\n\n"
        return

    last_status: str | None = None
    last_progress: int | None = None
    start_time = asyncio.get_event_loop().time()

    terminal_statuses = {
        "COMPLETED",
        "FAILED",
        "EXPIRED",
        "DRIFT_ABORT",
        "ROLLED_BACK",
        "MANUAL_INTERVENTION",
        "COMPENSATE_FAILED",
    }

    while True:
        try:
            status_view = await handle.query(DeviceChangeWorkflow.get_current_status)
        except Exception as exc:  # noqa: BLE001
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"
            break

        current_status_val = status_view.status.value if hasattr(status_view.status, "value") else str(status_view.status)

        if current_status_val != last_status or status_view.progress != last_progress:
            last_status = current_status_val
            last_progress = status_view.progress
            payload = {
                "trace_id": trace_id,
                "status": current_status_val,
                "current_step": status_view.current_step,
                "progress": status_view.progress,
                "awaiting_approval": status_view.awaiting_approval,
                "awaiting_rollback_confirm": status_view.awaiting_rollback_confirm,
                "pre_snapshot_hash": status_view.pre_snapshot_hash,
                "error": status_view.error,
            }
            yield f"event: progress\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

        if current_status_val in terminal_statuses:
            yield f"event: finish\ndata: {json.dumps({'trace_id': trace_id, 'final_status': current_status_val})}\n\n"
            break

        if (asyncio.get_event_loop().time() - start_time) > timeout_seconds:
            yield f"event: timeout\ndata: {json.dumps({'message': 'Stream closed due to timeout'})}\n\n"
            break

        await asyncio.sleep(0.8)


@router.get(
    "/{trace_id}/events",
    summary="Real-time Server-Sent Events (SSE) progress stream",
)
async def stream_run_events(trace_id: str) -> StreamingResponse:
    """Stream real-time workflow status transitions and execution progress via SSE."""
    return StreamingResponse(
        _stream_run_progress(trace_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
