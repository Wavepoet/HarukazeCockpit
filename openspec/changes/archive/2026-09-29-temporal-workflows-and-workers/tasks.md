# Tasks

## 1. Documentation & Architecture Reference

- [x] 1.1 Author standalone architectural guide `docs/markdown/服务架构与本地部署/12-Temporal工作流状态机与Saga补偿设计.md` covering workflow state machine, approval backpressure, pre-rollback confirmation gate, and network rollback cascade.
- [x] 1.2 Update `docs/markdown/服务架构与本地部署/02-长任务与恢复机制.md` to document the Temporal workflow topology, Saga compensation modes, and capacity backpressure eviction without touching unrelated sections.
- [x] 1.3 Update `docs/markdown/项目制作与编写过程.md` to record Part 4 architecture milestones and implementation details.

## 2. Configuration & Temporal Foundation

- [x] 2.1 Extend `src/backend/app/core/config.py` with `TEMPORAL_TASK_QUEUE`, `TEMPORAL_MAX_PENDING_APPROVALS`, and `EMBEDDED_WORKER` settings.
- [x] 2.2 Create `src/backend/app/temporal/schemas.py` defining Pydantic models and Enums for workflow inputs, outputs, signals, and queries (`WorkflowStatus`, `ApprovalDecision`, `RollbackDecision`, `CompensationMode`).
- [x] 2.3 Create `src/backend/app/temporal/client.py` providing Temporal client connection factory with resilient retry and health check.

## 3. Atomic Activities Engine

- [x] 3.1 Implement `src/backend/app/temporal/activities/snapshot.py` wrapping `SnapshotCollectorService` with skip-on-blank handling.
- [x] 3.2 Implement `src/backend/app/temporal/activities/rule_eval.py` wrapping `RuleEngine` for pre-flight security evaluation.
- [x] 3.3 Implement `src/backend/app/temporal/activities/execution.py` wrapping `CommandGateway` with output capture and real-time streaming teeing.
- [x] 3.4 Implement `src/backend/app/temporal/activities/rollback.py` supporting Mode 1 (Snapshot) and Mode 2 (Declarative), implementing the network rollback cascade (Replace priority -> Sandboxed inverse `no` script fallback) and failure circuit breaker.
- [x] 3.5 Implement `src/backend/app/temporal/activities/audit.py` recording structured execution audit records into `CommandAuditLog`.

## 4. Durable State Machine Workflows

- [x] 4.1 Implement `src/backend/app/temporal/workflows/device_change.py` with `DeviceChangeWorkflow` state machine, query handlers, and signal handlers.
- [x] 4.2 Implement indefinite approval suspension via `workflow.wait_condition` and queue capacity backpressure eviction (`TEMPORAL_MAX_PENDING_APPROVALS`).
- [x] 4.3 Implement post-approval awakening environment drift detection comparing re-collected snapshot hash with baseline.
- [x] 4.4 Implement pre-rollback operator confirmation gate and compensation dispatch on execution failures.

## 5. Hybrid Dual-Track Worker

- [x] 5.1 Implement `src/backend/app/temporal/worker.py` registering all workflows and activities to `hzrukaze-ops-queue` with graceful shutdown handling.
- [x] 5.2 Integrate embedded worker startup into FastAPI lifespan in `src/backend/app/main.py` conditional on `EMBEDDED_WORKER=true`.

## 6. Verification & Automated Testing

- [x] 6.1 Create `src/backend/tests/test_temporal_workflows.py` covering approval wait, backpressure expiration, drift re-check, pre-rollback confirmation, and rollback cascade.
- [x] 6.2 Execute complete test suite (`uv run pytest ../../tests/`) and ensure 100% tests pass.
- [x] 6.3 Run static analysis and linting (`uv run ruff check .`) and resolve any formatting or type issues.
