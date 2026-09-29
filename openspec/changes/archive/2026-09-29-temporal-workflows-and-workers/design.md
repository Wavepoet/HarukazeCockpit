# Design: Temporal Workflows, Workers, and Distributed Saga Orchestration

## Context

Temporal Server 1.24.2 is already configured and running via Docker Compose (gRPC port 7233, Web UI port 8088). The backend possesses mature lower-tier services: `CommandGateway` (Part 2), `RuleEngine` (Part 3), `SandboxExecutionService` (Part 3), and `SnapshotCollectorService` (Part 3.5). See `proposal.md` for motivation and scope.

Part 4 orchestrates these services into a resilient, replay-safe execution and compensation state machine.

## Goals / Non-Goals

**Goals:**
- Implement atomic activities isolating all external side effects: `SnapshotActivity`, `RuleEvalActivity`, `ExecuteCommandActivity`, `RollbackActivity`, and `AuditActivity`.
- Implement `DeviceChangeWorkflow` with support for:
  - Indefinite approval suspension (`wait_condition`) without artificial 24h timeouts;
  - Backend capacity backpressure threshold (`TEMPORAL_MAX_PENDING_APPROVALS`) with FIFO auto-eviction;
  - State drift re-check before executing approved operations;
  - Pre-rollback operator confirmation gate;
  - Multi-tier network rollback cascade (Replace priority -> Sandboxed inverse `no` script fallback);
  - Circuit breaker on compensation failure.
- Implement hybrid dual-track worker: standalone CLI `python -m app.temporal.worker` and optional embedded lifespan runner.
- Author standalone architectural guide `docs/markdown/服务架构与本地部署/12-Temporal工作流状态机与Saga补偿设计.md`.

**Non-Goals:**
- Frontend Web-PTY streaming implementation (handled in Part 5 & 6).
- Arbitrary code execution inside workflows (all dynamic scripting runs via sandboxes or activities).

## Decisions

### 1. Indefinite Wait with Threshold-Driven FIFO Eviction
- **Decision**: Workflows waiting for human approval do not set arbitrary wall-clock timeouts. Instead, they remain suspended until human intervention. If the count of pending approvals exceeds `TEMPORAL_MAX_PENDING_APPROVALS` (default: 200), the system evicts the oldest pending workflow as `EXPIRED`.
- **Rationale**: Real enterprise maintenance windows may span days or weeks. Killing pending workflows on arbitrary timers causes operational disruption. Threshold-based eviction protects the database and queue from unbounded accumulation.
- **Alternatives Considered**: Fixed 24h timeout (rejected for inflexibility); Infinite queue without limit (rejected due to memory and queue bloat risks).

### 2. Pre-Rollback Operator Confirmation Gate
- **Decision**: When command execution fails, the workflow freezes and alerts operators with a rollback request ticket. Rollback executes only after explicit human confirmation.
- **Rationale**: Blind automated rollbacks can cause secondary disasters if partial changes were intended or if the device is in a delicate transitional state. Operators must maintain control over whether to roll back or preserve the incident state.

### 3. Multi-Tier Rollback Cascade for Network Devices
- **Decision**: Network rollback attempts full configuration replacement (`configure replace flash:...` / `rollback configuration`) first. If unsupported, flash-constrained, or failing, it falls back to generating an inverse `no` / `undo` script via the compute sandbox (`ciscoconfparse`).
- **Rationale**: Full configuration replacement offers atomic, deterministic restoration down to whitespace. Inverse scripts provide a robust fallback when hardware or firmware does not support candidate/replacement modes.

### 4. Hybrid Dual-Track Worker Topology
- **Decision**: Provide `run_worker()` in `app/temporal/worker.py` runnable via `uv run python -m app.temporal.worker`. In development, an `EMBEDDED_WORKER=true` setting enables FastAPI lifespan to spawn the worker in-process.
- **Rationale**: Ensures complete process isolation and horizontal scaling in production without sacrificing zero-friction single-terminal development.

## Risks / Trade-offs

- **[Risk] Replay non-determinism breaking Temporal workflows** →
  *Mitigation*: Strictly enforce Temporal determinism rules: all random numbers, dates, DB calls, and network I/O are confined to Activities; workflows only use `workflow.now()`, `workflow.wait_condition()`, and deterministic logic.
- **[Risk] State drift during long-term suspension** →
  *Mitigation*: Upon receiving approval signals, the workflow re-collects the device snapshot and verifies that the current hash matches the baseline `pre_hash` before dispatching changes.
- **[Risk] Compensation activity failure leaving hardware unstable** →
  *Mitigation*: Retry twice with backoff; on persistent failure, mark the workflow as `COMPENSATE_FAILED`, set the device asset status to `maintenance`, and emit a P0 security alert.
