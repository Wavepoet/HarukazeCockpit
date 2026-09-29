# Proposal: Temporal Workflows, Workers, and Distributed Saga Orchestration

## Why

Executing enterprise operations across heterogeneous servers and network devices involves complex multi-step state transitions, network latency, and critical human approvals. A crash, network blip, or arbitrary short timeout during a long maintenance window can leave production devices in unknown or broken states.

The platform requires an authoritative workflow orchestration engine (Temporal) that provides durable state persistence, indefinite approval suspension without resource drain, pre-rollback human confirmation gates, and deterministic Saga compensation.

## What Changes

- **Temporal Activities Engine**: Implement atomic activities wrapping existing services:
  - `SnapshotActivity`: Executes `SnapshotCollectorService` (Pre/Post check, with skip-on-blank rule).
  - `RuleEvalActivity`: Executes `RuleEngine` microsecond pre-flight check.
  - `ExecuteCommandActivity`: Dispatches commands via `CommandGateway` with stream log teeing.
  - `RollbackActivity`: Implements multi-tier compensation (Replace priority -> Sandbox inverse `no` script fallback).
  - `AuditActivity`: Records structured execution trail into `command_audit_logs`.
- **Durable State Machine Workflows**:
  - `DeviceChangeWorkflow`: Single-device change workflow implementing pre-check, security evaluation, approval wait condition, execution, pre-rollback confirmation, and post-check diff.
- **Human-in-the-Loop Approval & Capacity Guard**:
  - Default indefinite suspension for pending approvals without arbitrary timeout.
  - Configurable backend queue backpressure threshold (`TEMPORAL_MAX_PENDING_APPROVALS`, default: 200) triggering FIFO expiration (`EXPIRED`) to prevent queue bloat.
  - Post-approval state drift re-check before execution.
- **Saga Distributed Compensation & Rollback**:
  - Pre-rollback operator confirmation gate: on failure, the workflow halts and notifies operators before initiating rollback.
  - Dual-mode support: Mode 1 (Snapshot-based baseline rollback, default) and Mode 2 (Declarative Do/Undo inverse command sequence).
  - Network cascade: `configure replace` / `rollback configuration` primary, sandboxed `ciscoconfparse` inverse command script secondary.
- **Hybrid Dual-Track Worker Topology**:
  - Standalone entrypoint `python -m app.temporal.worker` for production containerized horizontal scaling.
  - Embedded lifespan option (`EMBEDDED_WORKER=true`) for frictionless local development.
- **Documentation Architecture**:
  - Standalone design document `docs/markdown/服务架构与本地部署/12-Temporal工作流状态机与Saga补偿设计.md`.
  - Update `docs/markdown/服务架构与本地部署/02-长任务与恢复机制.md` and `docs/markdown/项目制作与编写过程.md`.

## Capabilities

### New Capabilities
- `temporal-workflows-and-workers`: Workflow and activity orchestration using Temporal, Human-in-the-Loop approval with capacity backpressure, Saga transaction compensation with pre-rollback confirmation and Replace/Undo cascade, and hybrid worker deployment.

### Modified Capabilities
<!-- None: integrates cleanly with existing capabilities (agent-execution-sandbox, security-rule-engine, device-inspection-profiles, device-adapters-and-protocols) -->

## Impact

- **New Modules**: `src/backend/app/temporal/` containing `config.py`, `client.py`, `schemas.py`, `worker.py`, `activities/`, and `workflows/`.
- **Configuration**: Extend `src/backend/app/core/config.py` with `TEMPORAL_TASK_QUEUE`, `TEMPORAL_MAX_PENDING_APPROVALS`, and `EMBEDDED_WORKER`.
- **Infrastructure**: Workers connect via gRPC to Temporal Server (port 7233) defined in Docker Compose.
- **Documentation**: New architectural reference `12-Temporal工作流状态机与Saga补偿设计.md` and roadmap milestone updates.
