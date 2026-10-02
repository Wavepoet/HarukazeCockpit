"""Operator approvals REST API controller."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.run import ApprovalDecisionRequest, RunPageResponse, RunResponse
from app.services.run_service import RunNotFoundError, RunService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/approvals", tags=["approvals"])


def get_run_service() -> RunService:
    """Dependency injector for RunService."""
    return RunService()


@router.get(
    "/pending",
    response_model=RunPageResponse,
    status_code=status.HTTP_200_OK,
    summary="List all pending approvals",
)
async def list_pending_approvals(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[RunService, Depends(get_run_service)],
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Page limit")] = 50,
) -> RunPageResponse:
    """Query change runs currently suspended in AWAITING_APPROVAL status."""
    items, total = await service.list_pending_approvals(
        session=session,
        page=page,
        limit=limit,
    )
    return RunPageResponse(
        total=total,
        items=[RunResponse.model_validate(item) for item in items],
        page=page,
        limit=limit,
    )


@router.post(
    "/{trace_id}/decision",
    response_model=RunResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit operator approval or rejection decision",
)
async def submit_approval_decision(
    trace_id: str,
    payload: ApprovalDecisionRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[RunService, Depends(get_run_service)],
) -> RunResponse:
    """Send operator decision signal to Temporal workflow and update run status."""
    try:
        run = await service.submit_approval_decision(
            session=session,
            trace_id=trace_id,
            decision=payload.decision,
            approver=payload.approver,
            reason=payload.reason,
        )
        return RunResponse.model_validate(run)
    except RunNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("Failed to submit approval decision for %s: %s", trace_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to dispatch approval signal: {exc}",
        ) from exc
