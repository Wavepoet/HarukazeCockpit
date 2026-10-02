"""Temporal workflow schemas, enums, signal inputs, and activity contracts."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WorkflowStatus(str, Enum):
    """Lifecycle phases and final states of DeviceChangeWorkflow."""

    INIT = "INIT"
    PRE_CHECK = "PRE_CHECK"
    RULE_EVAL = "RULE_EVAL"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    DRIFT_CHECK = "DRIFT_CHECK"
    EXECUTING = "EXECUTING"
    POST_CHECK = "POST_CHECK"
    AWAITING_ROLLBACK_CONFIRM = "AWAITING_ROLLBACK_CONFIRM"
    ROLLING_BACK = "ROLLING_BACK"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"
    DRIFT_ABORT = "DRIFT_ABORT"
    ROLLED_BACK = "ROLLED_BACK"
    MANUAL_INTERVENTION = "MANUAL_INTERVENTION"
    COMPENSATE_FAILED = "COMPENSATE_FAILED"


class ApprovalDecision(str, Enum):
    """Human operator approval decision."""

    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class RollbackDecision(str, Enum):
    """Human operator rollback confirmation choice."""

    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class CompensationMode(str, Enum):
    """Saga compensation strategy."""

    SNAPSHOT = "snapshot"
    DECLARATIVE = "declarative"


# --- Signal Models ---


class ApprovalSignalInput(BaseModel):
    """Signal payload when human operator approves or rejects pending change."""

    model_config = ConfigDict(extra="ignore")

    decision: ApprovalDecision
    approver: str
    reason: str = ""


class RollbackConfirmSignalInput(BaseModel):
    """Signal payload when human operator confirms or cancels rollback compensation."""

    model_config = ConfigDict(extra="ignore")

    confirmed: bool
    operator: str
    reason: str = ""


# --- Workflow I/O Models ---


class DeviceChangeInput(BaseModel):
    """Input payload for DeviceChangeWorkflow."""

    model_config = ConfigDict(extra="ignore")

    trace_id: str
    device_id: int
    commands: list[str]
    operator: str
    rollback_mode: CompensationMode = CompensationMode.SNAPSHOT
    undo_commands: list[str] = Field(default_factory=list)
    require_pre_snapshot: bool = True
    require_post_snapshot: bool = True


class DeviceChangeResult(BaseModel):
    """Final result payload returned by DeviceChangeWorkflow."""

    model_config = ConfigDict(extra="ignore")

    trace_id: str
    final_status: WorkflowStatus
    pre_snapshot_hash: str | None = None
    post_snapshot_hash: str | None = None
    diff_summary: str | None = None
    command_outputs: list[dict[str, Any]] = Field(default_factory=list)
    error_message: str | None = None
    rollback_executed: bool = False
    rollback_method: str | None = None


class WorkflowStatusView(BaseModel):
    """Query view for real-time Web HUD monitoring."""

    model_config = ConfigDict(extra="ignore")

    trace_id: str
    status: WorkflowStatus
    current_step: str
    progress: int = 0
    awaiting_approval: bool = False
    awaiting_rollback_confirm: bool = False
    pre_snapshot_hash: str | None = None
    error: str | None = None


# --- Activity I/O Models ---


class SnapshotActivityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    trace_id: str
    device_id: int
    phase: str  # "pre" or "post"


class SnapshotActivityResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: str  # "COLLECTED", "SKIPPED", "ERROR"
    config_hash: str | None = None
    file_path: str | None = None
    error: str | None = None


class RuleEvalActivityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    commands: list[str]
    device_id: int
    operator: str


class RuleEvalActivityResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    verdict: str  # "PASSED", "REQUIRE_APPROVAL", "BLOCKED"
    risk_level: str
    matched_rules: list[str] = Field(default_factory=list)
    audit_reasons: list[str] = Field(default_factory=list)


class ExecuteCommandsActivityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    trace_id: str
    device_id: int
    commands: list[str]
    operator: str


class ExecuteCommandsActivityResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    success: bool
    step_outputs: list[dict[str, Any]] = Field(default_factory=list)
    failed_step: int | None = None
    error: str | None = None


class RollbackActivityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    trace_id: str
    device_id: int
    mode: str = "snapshot"
    pre_snapshot_path: str | None = None
    undo_commands: list[str] = Field(default_factory=list)
    failed_step: int | None = None


class RollbackActivityResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    success: bool
    method: str  # "configure_replace", "inverse_script", "declarative", "none"
    executed_commands: list[str] = Field(default_factory=list)
    error: str | None = None


class AuditActivityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    trace_id: str
    device_id: int
    operator: str
    status: str
    details: dict[str, Any] = Field(default_factory=dict)


class AuditActivityResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    recorded: bool
    audit_id: int | None = None
    error: str | None = None


class MilestoneActivityInput(BaseModel):
    """Input payload for record_run_milestone activity."""

    model_config = ConfigDict(extra="ignore")

    trace_id: str
    device_id: int
    operator: str
    status: str
    current_step: str
    progress: int = 0
    commands_count: int = 0
    snapshot_diff_ref: str | None = None
    log_file_path: str | None = None
    error_summary: str | None = None


class MilestoneActivityResult(BaseModel):
    """Result payload for record_run_milestone activity."""

    model_config = ConfigDict(extra="ignore")

    recorded: bool
    error: str | None = None

