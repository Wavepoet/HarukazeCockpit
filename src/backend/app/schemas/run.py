"""Pydantic schemas for change runs, approvals, and execution lifecycle."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RunCreateRequest(BaseModel):
    """Payload for submitting an asynchronous change run."""

    model_config = ConfigDict(extra="forbid")

    device_id: int = Field(..., description="Target device asset ID")
    commands: list[str] = Field(..., min_length=1, description="List of command strings to execute")
    operator: str = Field(..., min_length=1, max_length=64, description="Operator username or Agent identity")
    rollback_mode: str = Field(default="snapshot", description="Rollback mode: 'snapshot' or 'declarative'")
    undo_commands: list[str] = Field(default_factory=list, description="Explicit reverse commands for rollback")
    require_pre_snapshot: bool = Field(default=True, description="Whether to collect pre-change state snapshot")
    require_post_snapshot: bool = Field(default=True, description="Whether to collect post-change state snapshot")


class RunResponse(BaseModel):
    """Single change run projection view."""

    model_config = ConfigDict(from_attributes=True)

    trace_id: str
    device_id: int
    operator: str
    status: str
    current_step: str
    progress: int
    commands_count: int
    snapshot_diff_ref: str | None = None
    log_file_path: str | None = None
    error_summary: str | None = None
    created_at: datetime
    updated_at: datetime


class RunPageResponse(BaseModel):
    """Paginated change runs list."""

    model_config = ConfigDict(from_attributes=True)

    total: int
    items: list[RunResponse]
    page: int
    limit: int


class ApprovalDecisionRequest(BaseModel):
    """Payload for submitting operator approval/rejection decision."""

    model_config = ConfigDict(extra="forbid")

    decision: str = Field(..., pattern="^(APPROVED|REJECTED)$", description="'APPROVED' or 'REJECTED'")
    approver: str = Field(..., min_length=1, max_length=64, description="Approver operator identity")
    reason: str = Field(default="", max_length=512, description="Approval or rejection explanation")


class RollbackConfirmRequest(BaseModel):
    """Payload for operator confirmation of Saga compensation."""

    model_config = ConfigDict(extra="forbid")

    confirmed: bool = Field(..., description="True to trigger cascade rollback; False to freeze in manual intervention")
    operator: str = Field(..., min_length=1, max_length=64, description="Operator confirming the rollback")
    reason: str = Field(default="", max_length=512, description="Rollback decision reason")
