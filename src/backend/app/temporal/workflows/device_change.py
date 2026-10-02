"""Temporal Workflow: Device change state machine with approval backpressure and Saga cascade."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.temporal.activities.audit import record_workflow_audit
    from app.temporal.activities.capacity import enforce_approval_capacity
    from app.temporal.activities.execution import execute_device_commands
    from app.temporal.activities.rollback import compensate_device_rollback
    from app.temporal.activities.rule_eval import evaluate_change_rules
    from app.temporal.activities.run_milestone import record_run_milestone
    from app.temporal.activities.snapshot import collect_device_snapshot
    from app.temporal.schemas import (
        ApprovalDecision,
        ApprovalSignalInput,
        AuditActivityInput,
        DeviceChangeInput,
        DeviceChangeResult,
        ExecuteCommandsActivityInput,
        MilestoneActivityInput,
        RollbackActivityInput,
        RollbackConfirmSignalInput,
        RuleEvalActivityInput,
        SnapshotActivityInput,
        WorkflowStatus,
        WorkflowStatusView,
    )



@workflow.defn(name="DeviceChangeWorkflow")
class DeviceChangeWorkflow:
    """State machine governing single-device infrastructure changes.

    Guarantees:
    - Indefinite wait on pending approval with threshold-driven FIFO eviction;
    - Post-approval awakening environment drift detection;
    - Halting for operator confirmation before initiating Saga rollback;
    - Multi-tier network rollback cascade (Replace priority -> Sandbox inverse script fallback);
    - Circuit breaker on total compensation failure.
    """

    def __init__(self) -> None:
        self.status: WorkflowStatus = WorkflowStatus.INIT
        self.current_step: str = "init"
        self.progress: int = 0
        self.approval_decision: ApprovalSignalInput | None = None
        self.rollback_decision: RollbackConfirmSignalInput | None = None
        self.expired: bool = False

        self.pre_snapshot_hash: str | None = None
        self.pre_snapshot_path: str | None = None
        self.post_snapshot_hash: str | None = None
        self.diff_summary: str | None = None
        self.command_outputs: list[dict[str, Any]] = []
        self.error_message: str | None = None
        self.rollback_executed: bool = False
        self.rollback_method: str | None = None

    # --- Signal Handlers ---

    @workflow.signal(name="approval_decision")
    def handle_approval(self, signal: ApprovalSignalInput) -> None:
        """Receive operator approval or rejection decision."""
        self.approval_decision = signal

    @workflow.signal(name="confirm_rollback")
    def handle_rollback_confirm(self, signal: RollbackConfirmSignalInput) -> None:
        """Receive operator confirmation or cancellation for Saga rollback."""
        self.rollback_decision = signal

    @workflow.signal(name="expire_signal")
    def handle_expire(self) -> None:
        """Receive FIFO backpressure expiration signal."""
        self.expired = True

    # --- Query Handlers ---

    @workflow.query(name="get_current_status")
    def get_current_status(self) -> WorkflowStatusView:
        """Query real-time workflow status view."""
        return WorkflowStatusView(
            trace_id="",  # Populated during execution
            status=self.status,
            current_step=self.current_step,
            progress=self.progress,
            awaiting_approval=self.status == WorkflowStatus.AWAITING_APPROVAL,
            awaiting_rollback_confirm=self.status == WorkflowStatus.AWAITING_ROLLBACK_CONFIRM,
            pre_snapshot_hash=self.pre_snapshot_hash,
            error=self.error_message,
        )

    @workflow.query(name="get_execution_progress")
    def get_execution_progress(self) -> int:
        """Query workflow progress percentage (0-100)."""
        return self.progress

    # --- Workflow Execution Entrypoint ---

    @workflow.run
    async def run(self, input_data: DeviceChangeInput) -> DeviceChangeResult:
        """Execute durable end-to-end device change workflow."""
        standard_retry = RetryPolicy(maximum_attempts=2)
        no_retry = RetryPolicy(maximum_attempts=1)  # Strict: no automated retry for command execution

        trace_id = input_data.trace_id
        device_id = input_data.device_id
        operator = input_data.operator

        # Step 1: Pre-Snapshot Collection (Skip-on-blank enforced in activity)
        self.status = WorkflowStatus.PRE_CHECK
        self.current_step = "pre_snapshot"
        self.progress = 10
        await self._record_milestone(trace_id, device_id, operator, commands_count=len(input_data.commands))

        if input_data.require_pre_snapshot:
            snap_res = await workflow.execute_activity(
                collect_device_snapshot,
                SnapshotActivityInput(trace_id=trace_id, device_id=device_id, phase="pre"),
                start_to_close_timeout=timedelta(seconds=90),
                retry_policy=standard_retry,
            )
            if snap_res.status == "COLLECTED":
                self.pre_snapshot_hash = snap_res.config_hash
                self.pre_snapshot_path = snap_res.file_path

        # Step 2: RuleEngine Pre-Flight Evaluation
        self.status = WorkflowStatus.RULE_EVAL
        self.current_step = "rule_evaluation"
        self.progress = 20

        rule_res = await workflow.execute_activity(
            evaluate_change_rules,
            RuleEvalActivityInput(commands=input_data.commands, device_id=device_id, operator=operator),
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=standard_retry,
        )

        if rule_res.verdict == "BLOCKED":
            self.status = WorkflowStatus.FAILED
            self.current_step = "blocked_by_rules"
            self.error_message = (
                f"Blocked by security rule(s): {', '.join(rule_res.matched_rules)}. "
                f"Reasons: {'; '.join(rule_res.audit_reasons)}"
            )
            await workflow.execute_activity(
                record_workflow_audit,
                AuditActivityInput(
                    trace_id=trace_id,
                    device_id=device_id,
                    operator=operator,
                    status="BLOCKED",
                    details={"error": self.error_message},
                ),
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=standard_retry,
            )
            await self._record_milestone(trace_id, device_id, operator, error_summary=self.error_message)
            return self._build_result(trace_id)

        # Step 3: Handle REQUIRE_APPROVAL with Indefinite Wait and Capacity Eviction
        if rule_res.verdict == "REQUIRE_APPROVAL":
            self.status = WorkflowStatus.AWAITING_APPROVAL
            self.current_step = "awaiting_approval"
            self.progress = 25

            # Enforce queue capacity backpressure
            await workflow.execute_activity(
                enforce_approval_capacity,
                trace_id,
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=standard_retry,
            )

            # Record audit milestone for awaiting approval
            await workflow.execute_activity(
                record_workflow_audit,
                AuditActivityInput(
                    trace_id=trace_id,
                    device_id=device_id,
                    operator=operator,
                    status="AWAITING_APPROVAL",
                    details={"rules": rule_res.matched_rules, "reasons": rule_res.audit_reasons},
                ),
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=standard_retry,
            )
            await self._record_milestone(trace_id, device_id, operator)


            # Indefinite wait until human intervention or FIFO backpressure eviction
            await workflow.wait_condition(lambda: self.approval_decision is not None or self.expired)

            if self.expired:
                self.status = WorkflowStatus.EXPIRED
                self.current_step = "expired"
                self.error_message = (
                    "Workflow expired due to pending approval queue capacity threshold reached"
                )
                await workflow.execute_activity(
                    record_workflow_audit,
                    AuditActivityInput(
                        trace_id=trace_id,
                        device_id=device_id,
                        operator=operator,
                        status="EXPIRED",
                        details={"reason": self.error_message},
                    ),
                    start_to_close_timeout=timedelta(seconds=30),
                    retry_policy=standard_retry,
                )
                await self._record_milestone(trace_id, device_id, operator, error_summary=self.error_message)
                return self._build_result(trace_id)

            if self.approval_decision.decision != ApprovalDecision.APPROVED:
                self.status = WorkflowStatus.FAILED
                self.current_step = "approval_rejected"
                self.error_message = (
                    f"Change rejected by operator {self.approval_decision.approver}: "
                    f"{self.approval_decision.reason}"
                )
                await workflow.execute_activity(
                    record_workflow_audit,
                    AuditActivityInput(
                        trace_id=trace_id,
                        device_id=device_id,
                        operator=operator,
                        status="REJECTED",
                        details={"approver": self.approval_decision.approver, "reason": self.approval_decision.reason},
                    ),
                    start_to_close_timeout=timedelta(seconds=30),
                    retry_policy=standard_retry,
                )
                await self._record_milestone(trace_id, device_id, operator, error_summary=self.error_message)
                return self._build_result(trace_id)

            # Step 3.5: Post-Approval Awakening Anti-Drift Check
            self.status = WorkflowStatus.DRIFT_CHECK
            self.current_step = "drift_verification"
            self.progress = 40

            if self.pre_snapshot_hash is not None:
                drift_snap = await workflow.execute_activity(
                    collect_device_snapshot,
                    SnapshotActivityInput(trace_id=trace_id, device_id=device_id, phase="drift_check"),
                    start_to_close_timeout=timedelta(seconds=90),
                    retry_policy=standard_retry,
                )
                if drift_snap.status == "COLLECTED" and drift_snap.config_hash != self.pre_snapshot_hash:
                    self.status = WorkflowStatus.DRIFT_ABORT
                    self.current_step = "drift_abort"
                    self.error_message = (
                        f"Environment drift detected! Initial baseline: {self.pre_snapshot_hash}, "
                        f"Current post-approval hash: {drift_snap.config_hash}."
                    )
                    await workflow.execute_activity(
                        record_workflow_audit,
                        AuditActivityInput(
                            trace_id=trace_id,
                            device_id=device_id,
                            operator=operator,
                            status="DRIFT_ABORT",
                            details={"error": self.error_message},
                        ),
                        start_to_close_timeout=timedelta(seconds=30),
                        retry_policy=standard_retry,
                    )
                    await self._record_milestone(trace_id, device_id, operator, error_summary=self.error_message)
                    return self._build_result(trace_id)

        # Step 4: Execute Commands on Target Device
        self.status = WorkflowStatus.EXECUTING
        self.current_step = "executing_commands"
        self.progress = 55
        await self._record_milestone(trace_id, device_id, operator)

        exec_res = await workflow.execute_activity(
            execute_device_commands,
            ExecuteCommandsActivityInput(
                trace_id=trace_id,
                device_id=device_id,
                commands=input_data.commands,
                operator=operator,
            ),
            start_to_close_timeout=timedelta(seconds=300),
            retry_policy=no_retry,
        )
        self.command_outputs = exec_res.step_outputs

        if not exec_res.success:
            # Pre-Rollback Operator Confirmation Gate: HALT AND AWAIT OPERATOR CONFIRMATION
            self.status = WorkflowStatus.AWAITING_ROLLBACK_CONFIRM
            self.current_step = "awaiting_rollback_confirm"
            self.progress = 65
            self.error_message = exec_res.error

            await workflow.execute_activity(
                record_workflow_audit,
                AuditActivityInput(
                    trace_id=trace_id,
                    device_id=device_id,
                    operator=operator,
                    status="AWAITING_ROLLBACK_CONFIRM",
                    details={"error": exec_res.error, "failed_step": exec_res.failed_step},
                ),
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=standard_retry,
            )
            await self._record_milestone(trace_id, device_id, operator, error_summary=self.error_message)

            # Indefinite wait for operator rollback decision
            await workflow.wait_condition(lambda: self.rollback_decision is not None)

            if self.rollback_decision.confirmed:
                # Operator confirmed rollback: Execute multi-tier cascade
                self.status = WorkflowStatus.ROLLING_BACK
                self.current_step = "rolling_back"
                self.progress = 75

                rollback_res = await workflow.execute_activity(
                    compensate_device_rollback,
                    RollbackActivityInput(
                        trace_id=trace_id,
                        device_id=device_id,
                        mode=input_data.rollback_mode.value,
                        pre_snapshot_path=self.pre_snapshot_path,
                        undo_commands=input_data.undo_commands,
                        failed_step=exec_res.failed_step,
                    ),
                    start_to_close_timeout=timedelta(seconds=180),
                    retry_policy=standard_retry,
                )
                self.rollback_executed = True
                self.rollback_method = rollback_res.method

                if rollback_res.success:
                    self.status = WorkflowStatus.ROLLED_BACK
                    self.current_step = "rolled_back"
                else:
                    self.status = WorkflowStatus.COMPENSATE_FAILED
                    self.current_step = "compensate_failed"
                    self.error_message = (
                        f"Execution failed ({exec_res.error}) AND rollback failed: {rollback_res.error}"
                    )
            else:
                # Operator rejected rollback: Keep incident scene for manual inspection
                self.status = WorkflowStatus.MANUAL_INTERVENTION
                self.current_step = "manual_intervention"
                self.error_message = (
                    f"Execution failed ({exec_res.error}). Operator {self.rollback_decision.operator} "
                    f"requested manual intervention without automated rollback."
                )

            await workflow.execute_activity(
                record_workflow_audit,
                AuditActivityInput(
                    trace_id=trace_id,
                    device_id=device_id,
                    operator=operator,
                    status=self.status.value,
                    details={
                        "error": self.error_message,
                        "rollback_method": self.rollback_method,
                        "rollback_executed": self.rollback_executed,
                    },
                ),
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=standard_retry,
            )
            await self._record_milestone(trace_id, device_id, operator, error_summary=self.error_message)
            return self._build_result(trace_id)

        # Step 5: Post-Snapshot Collection & Diff
        self.status = WorkflowStatus.POST_CHECK
        self.current_step = "post_snapshot"
        self.progress = 85

        if input_data.require_post_snapshot:
            post_snap = await workflow.execute_activity(
                collect_device_snapshot,
                SnapshotActivityInput(trace_id=trace_id, device_id=device_id, phase="post"),
                start_to_close_timeout=timedelta(seconds=90),
                retry_policy=standard_retry,
            )
            if post_snap.status == "COLLECTED":
                self.post_snapshot_hash = post_snap.config_hash
                if self.pre_snapshot_hash:
                    if self.pre_snapshot_hash != self.post_snapshot_hash:
                        self.diff_summary = f"Configuration modified: hash changed from {self.pre_snapshot_hash[:8]} to {self.post_snapshot_hash[:8]}"
                    else:
                        self.diff_summary = "Configuration identical before and after change."

        # Step 6: Workflow Completed
        self.status = WorkflowStatus.COMPLETED
        self.current_step = "completed"
        self.progress = 100

        await workflow.execute_activity(
            record_workflow_audit,
            AuditActivityInput(
                trace_id=trace_id,
                device_id=device_id,
                operator=operator,
                status="COMPLETED",
                details={
                    "pre_hash": self.pre_snapshot_hash,
                    "post_hash": self.post_snapshot_hash,
                    "steps_count": len(self.command_outputs),
                },
            ),
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=standard_retry,
        )
        await self._record_milestone(trace_id, device_id, operator, snapshot_diff_ref=self.diff_summary)

        return self._build_result(trace_id)


    def _build_result(self, trace_id: str) -> DeviceChangeResult:
        """Construct immutable final workflow result."""
        return DeviceChangeResult(
            trace_id=trace_id,
            final_status=self.status,
            pre_snapshot_hash=self.pre_snapshot_hash,
            post_snapshot_hash=self.post_snapshot_hash,
            diff_summary=self.diff_summary,
            command_outputs=self.command_outputs,
            error_message=self.error_message,
            rollback_executed=self.rollback_executed,
            rollback_method=self.rollback_method,
        )

    async def _record_milestone(
        self,
        trace_id: str,
        device_id: int,
        operator: str,
        commands_count: int = 0,
        snapshot_diff_ref: str | None = None,
        log_file_path: str | None = None,
        error_summary: str | None = None,
    ) -> None:
        """Persist workflow milestone transition into change_runs CQRS table."""
        try:
            await workflow.execute_activity(
                record_run_milestone,
                MilestoneActivityInput(
                    trace_id=trace_id,
                    device_id=device_id,
                    operator=operator,
                    status=self.status.value,
                    current_step=self.current_step,
                    progress=self.progress,
                    commands_count=commands_count,
                    snapshot_diff_ref=snapshot_diff_ref or self.diff_summary,
                    log_file_path=log_file_path,
                    error_summary=error_summary or self.error_message,
                ),
                start_to_close_timeout=timedelta(seconds=20),
                retry_policy=RetryPolicy(maximum_attempts=2),
            )
        except Exception as exc:  # noqa: BLE001
            workflow.logger.warning("Failed to record milestone for %s: %s", trace_id, exc)


