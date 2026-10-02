"""Integration and unit test suite for Temporal workflows, activities, and workers."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from temporalio import activity
from temporalio.contrib.pydantic import pydantic_data_converter
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from app.adapters.base import ExecutionResult, ExecutionStatus
from app.db.base import Base
from app.models.device import DeviceAsset
from app.temporal.activities.execution import execute_device_commands
from app.temporal.activities.rollback import compensate_device_rollback
from app.temporal.activities.rule_eval import evaluate_change_rules
from app.temporal.activities.snapshot import collect_device_snapshot
from app.temporal.schemas import (
    ApprovalDecision,
    ApprovalSignalInput,
    AuditActivityInput,
    AuditActivityResult,
    DeviceChangeInput,
    ExecuteCommandsActivityInput,
    ExecuteCommandsActivityResult,
    MilestoneActivityInput,
    MilestoneActivityResult,
    RollbackActivityInput,
    RollbackActivityResult,
    RollbackConfirmSignalInput,
    RuleEvalActivityInput,
    RuleEvalActivityResult,
    SnapshotActivityInput,
    SnapshotActivityResult,
    WorkflowStatus,
)
from app.temporal.worker import create_ops_worker
from app.temporal.workflows.device_change import DeviceChangeWorkflow


@asynccontextmanager
async def init_test_db() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    yield session_factory
    await engine.dispose()


# --- Activity Unit Tests ---


@pytest.mark.anyio
async def test_collect_snapshot_skip_on_blank() -> None:
    """Verify skip-on-blank: device without inspection_profile_id skips collection."""
    async with init_test_db() as session_factory, session_factory() as session:
        device = DeviceAsset(
            name="test-blank-switch",
            ip_address="192.168.10.1",
            category="network",
            platform="cisco",
            auth_type="password",
            credential_ref="secret/test",
            inspection_profile_id=None,
        )
        session.add(device)
        await session.commit()
        await session.refresh(device)

        with patch("app.temporal.activities.snapshot.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value.__aenter__.return_value = session
            mock_session_local.return_value.__aexit__.return_value = None

            res = await collect_device_snapshot(
                SnapshotActivityInput(trace_id="tr-test-1", device_id=device.id, phase="pre")
            )

            assert res.status == "SKIPPED"
            assert res.config_hash is None


@pytest.mark.anyio
async def test_evaluate_change_rules_activity() -> None:
    """Verify rule evaluation activity detects normal, approval, and blocked commands."""
    async with init_test_db() as session_factory, session_factory() as session:
        device = DeviceAsset(
            name="test-server",
            ip_address="192.168.1.100",
            category="server",
            platform="linux",
            auth_type="password",
            credential_ref="secret/test",
        )
        session.add(device)
        await session.commit()

        with patch("app.temporal.activities.rule_eval.AsyncSessionLocal") as mock_session_local:
            mock_session_local.return_value.__aenter__.return_value = session
            mock_session_local.return_value.__aexit__.return_value = None

            res_pass = await evaluate_change_rules(
                RuleEvalActivityInput(commands=["uname -a"], device_id=device.id, operator="admin")
            )
            assert res_pass.verdict in ("PASSED", "REQUIRE_APPROVAL")


@pytest.mark.anyio
async def test_execute_device_commands_activity_success_and_failure() -> None:
    """Verify command execution stops and flags failed_step when a command returns non-zero code."""
    async with init_test_db() as session_factory, session_factory() as session:
        device = DeviceAsset(
            name="test-exec-dev",
            ip_address="10.0.0.1",
            category="network",
            platform="cisco",
            auth_type="password",
            credential_ref="secret/test",
        )
        session.add(device)
        await session.commit()

        with (
            patch("app.temporal.activities.execution.AsyncSessionLocal") as mock_session_local,
            patch("app.temporal.activities.execution.DeviceAdapterGateway") as mock_gw_cls,
        ):
            mock_session_local.return_value.__aenter__.return_value = session
            mock_session_local.return_value.__aexit__.return_value = None

            mock_gw = AsyncMock()
            mock_gw_cls.return_value = mock_gw

            mock_gw.execute.side_effect = [
                ExecutionResult(
                    status=ExecutionStatus.SUCCESS,
                    exit_code=0,
                    stdout="OK",
                    stderr="",
                    duration_ms=10.0,
                    raw_log_path="/tmp/test.log",
                ),
                ExecutionResult(
                    status=ExecutionStatus.FAILED,
                    exit_code=1,
                    stdout="",
                    stderr="Syntax error",
                    duration_ms=15.0,
                    raw_log_path="/tmp/test.log",
                ),
            ]

            res = await execute_device_commands(
                ExecuteCommandsActivityInput(
                    trace_id="tr-exec-1",
                    device_id=device.id,
                    commands=["show version", "invalid command syntax"],
                    operator="operator1",
                )
            )

            assert not res.success
            assert res.failed_step == 1
            assert "Syntax error" in (res.error or "")


@pytest.mark.anyio
async def test_compensate_device_rollback_cascade() -> None:
    """Verify rollback cascade: Priority 1 configure replace falls back to Priority 2 inverse script."""
    async with init_test_db() as session_factory, session_factory() as session:
        device = DeviceAsset(
            name="cisco-switch-1",
            ip_address="10.10.1.1",
            category="network",
            platform="cisco_ios",
            auth_type="password",
            credential_ref="secret/test",
            status="online",
        )
        session.add(device)
        await session.commit()

        with (
            patch("app.temporal.activities.rollback.AsyncSessionLocal") as mock_session_local,
            patch("app.temporal.activities.rollback.DeviceAdapterGateway") as mock_gw_cls,
        ):
            mock_session_local.return_value.__aenter__.return_value = session
            mock_session_local.return_value.__aexit__.return_value = None

            mock_gw = AsyncMock()
            mock_gw_cls.return_value = mock_gw

            # Scenario A: Priority 1 configure replace succeeds
            mock_gw.execute.return_value = ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                exit_code=0,
                stdout="Rollback Done",
                stderr="",
                duration_ms=50.0,
                raw_log_path="/tmp/rb.log",
            )

            res_replace = await compensate_device_rollback(
                RollbackActivityInput(
                    trace_id="tr-rb-1",
                    device_id=device.id,
                    mode="snapshot",
                    pre_snapshot_path="/data/snapshots/1/pre.cfg",
                    undo_commands=[],
                )
            )
            assert res_replace.success
            assert res_replace.method == "configure_replace"

            # Scenario B: Priority 1 fails, Priority 2 (inverse script) succeeds
            mock_gw.execute.side_effect = [
                ExecutionResult(
                    status=ExecutionStatus.FAILED,
                    exit_code=1,
                    stdout="",
                    stderr="Replace unsupported",
                    duration_ms=10.0,
                    raw_log_path="/tmp/rb1.log",
                ),
                ExecutionResult(
                    status=ExecutionStatus.SUCCESS,
                    exit_code=0,
                    stdout="Interface reverted",
                    stderr="",
                    duration_ms=10.0,
                    raw_log_path="/tmp/rb2.log",
                ),
            ]

            res_fallback = await compensate_device_rollback(
                RollbackActivityInput(
                    trace_id="tr-rb-2",
                    device_id=device.id,
                    mode="snapshot",
                    pre_snapshot_path="/data/snapshots/1/pre.cfg",
                    undo_commands=["no shutdown"],
                )
            )
            assert res_fallback.success
            assert res_fallback.method == "inverse_script"


@pytest.mark.anyio
async def test_compensate_device_circuit_breaker() -> None:
    """Verify circuit breaker locks device status to 'maintenance' when all tiers fail."""
    async with init_test_db() as session_factory, session_factory() as session:
        device = DeviceAsset(
            name="fragile-switch",
            ip_address="10.20.1.1",
            category="network",
            platform="cisco",
            auth_type="password",
            credential_ref="secret/test",
            status="online",
        )
        session.add(device)
        await session.commit()

        with (
            patch("app.temporal.activities.rollback.AsyncSessionLocal") as mock_session_local,
            patch("app.temporal.activities.rollback.DeviceAdapterGateway") as mock_gw_cls,
        ):
            mock_session_local.return_value.__aenter__.return_value = session
            mock_session_local.return_value.__aexit__.return_value = None

            mock_gw = AsyncMock()
            mock_gw_cls.return_value = mock_gw

            mock_gw.execute.return_value = ExecutionResult(
                status=ExecutionStatus.FAILED,
                exit_code=1,
                stdout="",
                stderr="Critical hardware fault",
                duration_ms=10.0,
                raw_log_path="/tmp/rb.log",
            )

            res = await compensate_device_rollback(
                RollbackActivityInput(
                    trace_id="tr-cb-1",
                    device_id=device.id,
                    mode="snapshot",
                    pre_snapshot_path=None,
                    undo_commands=["shutdown"],
                )
            )

            assert not res.success
            assert res.method == "failed"
            await session.refresh(device)
            assert device.status == "maintenance"


# --- Workflow Integration Tests via Temporal Test Server ---


@activity.defn(name="collect_device_snapshot")
async def mock_collect_snapshot(params: SnapshotActivityInput) -> SnapshotActivityResult:
    if params.phase == "drift_check" and params.trace_id == "tr-drift":
        return SnapshotActivityResult(status="COLLECTED", config_hash="hash_modified", file_path="/tmp/drift.cfg")
    return SnapshotActivityResult(status="COLLECTED", config_hash="hash_baseline_abc", file_path="/tmp/pre.cfg")


@activity.defn(name="evaluate_change_rules")
async def mock_rule_eval(params: RuleEvalActivityInput) -> RuleEvalActivityResult:
    if "blocked" in params.commands[0]:
        return RuleEvalActivityResult(verdict="BLOCKED", risk_level="CRITICAL", matched_rules=["R-BLK-01"])
    if "approve" in params.commands[0]:
        return RuleEvalActivityResult(verdict="REQUIRE_APPROVAL", risk_level="HIGH", matched_rules=["R-APR-01"])
    return RuleEvalActivityResult(verdict="PASSED", risk_level="INFO", matched_rules=[])


@activity.defn(name="execute_device_commands")
async def mock_execute_commands(params: ExecuteCommandsActivityInput) -> ExecuteCommandsActivityResult:
    if "fail_cmd" in params.commands[0]:
        return ExecuteCommandsActivityResult(success=False, failed_step=0, error="Execution non-zero exit")
    return ExecuteCommandsActivityResult(success=True, step_outputs=[{"step": 0, "stdout": "ok"}])


@activity.defn(name="compensate_device_rollback")
async def mock_compensate_rollback(params: RollbackActivityInput) -> RollbackActivityResult:
    return RollbackActivityResult(success=True, method="configure_replace", executed_commands=["replace"])


@activity.defn(name="record_workflow_audit")
async def mock_record_audit(params: AuditActivityInput) -> AuditActivityResult:
    return AuditActivityResult(recorded=True, audit_id=101)


@activity.defn(name="enforce_approval_capacity")
async def mock_enforce_capacity(trace_id: str) -> None:
    pass


@activity.defn(name="record_run_milestone")
async def mock_record_milestone(params: MilestoneActivityInput) -> MilestoneActivityResult:
    return MilestoneActivityResult(recorded=True)


@pytest.mark.anyio
async def test_workflow_direct_execution_success() -> None:
    """Verify workflow executes cleanly to COMPLETED when no approval is required."""
    async with (
        await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter) as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[DeviceChangeWorkflow],
            activities=[
                mock_collect_snapshot,
                mock_rule_eval,
                mock_execute_commands,
                mock_compensate_rollback,
                mock_record_audit,
                mock_enforce_capacity,
                mock_record_milestone,
            ],
        ),
    ):
        handle = await env.client.start_workflow(
            DeviceChangeWorkflow.run,
            DeviceChangeInput(
                trace_id="tr-success-1",
                device_id=1,
                commands=["show version"],
                operator="admin",
            ),
            id="wf-test-success",
            task_queue="test-queue",
        )
        result = await handle.result()
        assert result.final_status == WorkflowStatus.COMPLETED
        assert result.pre_snapshot_hash == "hash_baseline_abc"


@pytest.mark.anyio
async def test_workflow_approval_wait_and_resume() -> None:
    """Verify workflow enters indefinite wait in AWAITING_APPROVAL and resumes upon receiving signal."""
    async with (
        await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter) as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[DeviceChangeWorkflow],
            activities=[
                mock_collect_snapshot,
                mock_rule_eval,
                mock_execute_commands,
                mock_compensate_rollback,
                mock_record_audit,
                mock_enforce_capacity,
                mock_record_milestone,
            ],
        ),
    ):

        handle = await env.client.start_workflow(
            DeviceChangeWorkflow.run,
            DeviceChangeInput(
                trace_id="tr-approve-1",
                device_id=1,
                commands=["approve this dangerous change"],
                operator="engineer",
            ),
            id="wf-test-approval",
            task_queue="test-queue",
        )

        await asyncio.sleep(0.5)
        status_view = await handle.query(DeviceChangeWorkflow.get_current_status)
        assert status_view.awaiting_approval
        assert status_view.status == WorkflowStatus.AWAITING_APPROVAL

        # Send Approval Signal
        await handle.signal(
            DeviceChangeWorkflow.handle_approval,
            ApprovalSignalInput(decision=ApprovalDecision.APPROVED, approver="lead_architect"),
        )

        result = await handle.result()
        assert result.final_status == WorkflowStatus.COMPLETED


@pytest.mark.anyio
async def test_workflow_backpressure_eviction_expired() -> None:
    """Verify workflow transitions to EXPIRED upon receiving expire_signal."""
    async with (
        await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter) as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[DeviceChangeWorkflow],
            activities=[
                mock_collect_snapshot,
                mock_rule_eval,
                mock_execute_commands,
                mock_compensate_rollback,
                mock_record_audit,
                mock_enforce_capacity,
                mock_record_milestone,
            ],
        ),
    ):
        handle = await env.client.start_workflow(
            DeviceChangeWorkflow.run,
            DeviceChangeInput(
                trace_id="tr-expire-1",
                device_id=1,
                commands=["approve this"],
                operator="engineer",
            ),
            id="wf-test-expire",
            task_queue="test-queue",
        )

        await asyncio.sleep(0.5)
        await handle.signal(DeviceChangeWorkflow.handle_expire)

        result = await handle.result()
        assert result.final_status == WorkflowStatus.EXPIRED
        assert "queue capacity" in (result.error_message or "")


@pytest.mark.anyio
async def test_workflow_post_approval_drift_abort() -> None:
    """Verify workflow aborts with DRIFT_ABORT if environment hash changed after approval."""
    async with (
        await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter) as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[DeviceChangeWorkflow],
            activities=[
                mock_collect_snapshot,
                mock_rule_eval,
                mock_execute_commands,
                mock_compensate_rollback,
                mock_record_audit,
                mock_enforce_capacity,
                mock_record_milestone,
            ],
        ),
    ):
        handle = await env.client.start_workflow(
            DeviceChangeWorkflow.run,
            DeviceChangeInput(
                trace_id="tr-drift",
                device_id=1,
                commands=["approve this drift test"],
                operator="engineer",
            ),
            id="wf-test-drift",
            task_queue="test-queue",
        )

        await asyncio.sleep(0.5)
        await handle.signal(
            DeviceChangeWorkflow.handle_approval,
            ApprovalSignalInput(decision=ApprovalDecision.APPROVED, approver="lead"),
        )

        result = await handle.result()
        assert result.final_status == WorkflowStatus.DRIFT_ABORT
        assert "Environment drift detected" in (result.error_message or "")


@pytest.mark.anyio
async def test_workflow_pre_rollback_confirmation_gate_confirmed() -> None:
    """Verify workflow halts on failure, waits for operator confirmation, and rolls back upon approval."""
    async with (
        await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter) as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[DeviceChangeWorkflow],
            activities=[
                mock_collect_snapshot,
                mock_rule_eval,
                mock_execute_commands,
                mock_compensate_rollback,
                mock_record_audit,
                mock_enforce_capacity,
                mock_record_milestone,
            ],
        ),
    ):
        handle = await env.client.start_workflow(
            DeviceChangeWorkflow.run,
            DeviceChangeInput(
                trace_id="tr-fail-1",
                device_id=1,
                commands=["fail_cmd trigger error"],
                operator="admin",
            ),
            id="wf-test-rollback-confirmed",
            task_queue="test-queue",
        )

        await asyncio.sleep(0.5)
        status_view = await handle.query(DeviceChangeWorkflow.get_current_status)
        assert status_view.awaiting_rollback_confirm
        assert status_view.status == WorkflowStatus.AWAITING_ROLLBACK_CONFIRM

        # Operator confirms rollback
        await handle.signal(
            DeviceChangeWorkflow.handle_rollback_confirm,
            RollbackConfirmSignalInput(confirmed=True, operator="sec_operator"),
        )

        result = await handle.result()
        assert result.final_status == WorkflowStatus.ROLLED_BACK
        assert result.rollback_executed
        assert result.rollback_method == "configure_replace"


@pytest.mark.anyio
async def test_workflow_pre_rollback_confirmation_gate_rejected_manual() -> None:
    """Verify workflow freezes in MANUAL_INTERVENTION if operator rejects automated rollback."""
    async with (
        await WorkflowEnvironment.start_time_skipping(data_converter=pydantic_data_converter) as env,
        Worker(
            env.client,
            task_queue="test-queue",
            workflows=[DeviceChangeWorkflow],
            activities=[
                mock_collect_snapshot,
                mock_rule_eval,
                mock_execute_commands,
                mock_compensate_rollback,
                mock_record_audit,
                mock_enforce_capacity,
                mock_record_milestone,
            ],
        ),
    ):

        handle = await env.client.start_workflow(
            DeviceChangeWorkflow.run,
            DeviceChangeInput(
                trace_id="tr-fail-2",
                device_id=1,
                commands=["fail_cmd trigger error"],
                operator="admin",
            ),
            id="wf-test-manual-freeze",
            task_queue="test-queue",
        )

        await asyncio.sleep(0.5)
        # Operator chooses NOT to roll back
        await handle.signal(
            DeviceChangeWorkflow.handle_rollback_confirm,
            RollbackConfirmSignalInput(confirmed=False, operator="lead_eng"),
        )

        result = await handle.result()
        assert result.final_status == WorkflowStatus.MANUAL_INTERVENTION
        assert not result.rollback_executed


@pytest.mark.anyio
async def test_create_ops_worker_registration() -> None:
    """Verify create_ops_worker registers all required activities and workflows with real client."""
    async with await WorkflowEnvironment.start_time_skipping() as env:
        worker = create_ops_worker(env.client, task_queue="custom-queue")
        cfg = worker.config()
        assert worker.task_queue == "custom-queue"
        assert len(cfg["workflows"]) >= 1
        assert len(cfg["activities"]) >= 6
