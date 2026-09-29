# Spec Delta: Temporal Workflows, Workers, and Distributed Saga Orchestration

## Purpose

Provides durable, fault-tolerant workflow orchestration and worker processes for heterogeneous infrastructure changes, enforcing Human-in-the-Loop approval suspension with capacity backpressure, and deterministic Saga compensation with pre-rollback operator confirmation.

## ADDED Requirements

### Requirement: Atomic Operations Activity Suite
The system SHALL provide atomic Temporal Activity definitions that isolate all external I/O, network communication, and database side-effects, including state snapshot collection, rule pre-flight evaluation, command gateway execution, multi-tier rollback compensation, and audit logging.

#### Scenario: Executing command activity with audit trail
- **WHEN** an execute command activity is invoked for a target device
- **THEN** the activity executes the command through `CommandGateway`, streams raw interaction output into persistent logs, and records a structured `CommandAuditLog` entry.

#### Scenario: Collecting snapshot activity respecting skip-on-blank
- **WHEN** a snapshot collection activity is invoked for a device without a configured inspection profile
- **THEN** the activity returns a `SKIPPED` status without issuing commands to the target device.

### Requirement: Human-in-the-Loop Approval and Backpressure Expiration
The system SHALL suspend workflows indefinitely upon encountering a `REQUIRE_APPROVAL` security verdict, provide capacity backpressure eviction when the pending queue exceeds a configured threshold, and verify environment consistency before executing approved operations.

#### Scenario: Indefinite approval suspension and signal awakening
- **WHEN** a workflow evaluates commands requiring approval
- **THEN** the workflow enters an indefinite wait state without timing out, and resumes execution only upon receiving an `approval_decision_signal`.

#### Scenario: Queue capacity backpressure eviction
- **WHEN** the count of pending approval workflows exceeds `TEMPORAL_MAX_PENDING_APPROVALS`
- **THEN** the system marks the oldest unapproved workflow as `EXPIRED` and cancels it gracefully to prevent queue bloat.

#### Scenario: Environment drift detection upon approval awakening
- **WHEN** an approval signal is received after an extended wait
- **THEN** the system re-computes the target device state hash against the initial baseline, and halts execution with an `EnvironmentDriftAlert` if the hashes differ.

### Requirement: Distributed Saga Compensation with Pre-Rollback Confirmation
The system SHALL NOT automatically revert failed changes without human authorization; upon execution failure, the workflow SHALL halt, notify operators with a rollback request, and upon confirmation execute a multi-tier rollback cascade.

#### Scenario: Halting for pre-rollback operator confirmation
- **WHEN** a change command execution fails or raises an error
- **THEN** the workflow halts, registers a rollback confirmation ticket, and waits for operator confirmation before executing any compensating commands.

#### Scenario: Network rollback cascade execution
- **WHEN** an operator confirms rollback for a network device
- **THEN** the compensation activity attempts full configuration replacement (`configure replace` / `rollback configuration`) first, and falls back to sandboxed inverse `no` script execution if replacement fails or is unsupported.

#### Scenario: Compensation failure circuit breaker
- **WHEN** both tiers of rollback compensation fail
- **THEN** the workflow marks the execution as `COMPENSATE_FAILED`, sets the device status to maintenance, and raises a critical security alert.

### Requirement: Hybrid Dual-Track Worker Process Topology
The system SHALL support both standalone worker process execution for production containerization and embedded lifespan execution for local development, listening on a unified task queue.

#### Scenario: Standalone worker execution
- **WHEN** the worker is launched via CLI `python -m app.temporal.worker`
- **THEN** the worker initializes its independent database connection pool, syncs rule definitions, and begins polling the `hzrukaze-ops-queue`.

#### Scenario: Embedded worker execution
- **WHEN** `EMBEDDED_WORKER` is set to true in application settings
- **THEN** the FastAPI application lifespan spawns the worker as a background asyncio task sharing the runtime process.
